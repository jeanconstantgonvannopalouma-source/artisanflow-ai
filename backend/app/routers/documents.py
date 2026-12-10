from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel
from typing import Optional, List
import logging
from app.database import get_db
from app.agents.ceo_agent import CEOAgent
from app.services.document_parser import (
    extract_text_from_pdf,
    extract_text_from_image,
    parse_structured_quote_lines
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["Documents & Ingestion"])
ceo_agent = CEOAgent()

class TextInputSchema(BaseModel):
    raw_text: Optional[str] = None
    text: Optional[str] = None

def get_tenant_catalog_and_settings(db: Session, tenant_id: str):
    # 1. Catalogue personnel de l'artisan
    catalog_sql = text("""
        SELECT reference, title, description, unit,
               COALESCE(unit_price_ht, price_ht, 0.0) as unit_price_ht,
               COALESCE(cost_ht, 0.0) as cost_ht,
               COALESCE(vat_rate, 10.0) as vat_rate
        FROM catalog_items
        WHERE (tenant_id = :t OR tenant_id IS NULL)
    """)
    rows = db.execute(catalog_sql, {"t": tenant_id}).mappings().all()
    catalog = [
        {
            "reference": r["reference"] or "",
            "title": r["title"] or "",
            "description": r["description"] or "",
            "unit": r["unit"] or "u",
            "unit_price_ht": float(r["unit_price_ht"] or 0.0),
            "price_ht": float(r["unit_price_ht"] or 0.0),
            "cost_ht": float(r["cost_ht"] or 0.0),
            "vat_rate": float(r["vat_rate"] or 10.0)
        }
        for r in rows
    ]

    # 2. Paramètres de l'entreprise (taux horaire, marge cible)
    settings_sql = text("""
        SELECT hourly_rate_ht, margin_target_pct, company_name, trade
        FROM company_settings
        WHERE tenant_id = :t
        LIMIT 1
    """)
    comp = db.execute(settings_sql, {"t": tenant_id}).mappings().first()
    company_info = {
        "hourly_rate_ht": float(comp["hourly_rate_ht"]) if (comp and comp["hourly_rate_ht"]) else 65.0,
        "margin_target_pct": float(comp["margin_target_pct"]) if (comp and comp["margin_target_pct"]) else 35.0,
        "company_name": comp["company_name"] if comp else "Mon Entreprise BTP",
        "trade": comp["trade"] if comp else "BTP"
    }

    return catalog, company_info

@router.post("/process-text")
def process_text_notes(
    data: TextInputSchema,
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Analyse une note écrite avec le bouclier anti-hallucination."""
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    input_text = (data.raw_text or data.text or "").strip()
    if not input_text:
        raise HTTPException(status_code=400, detail="Veuillez saisir votre note de chantier à chiffrer.")

    catalog, company_info = get_tenant_catalog_and_settings(db, active_tenant)
    result = ceo_agent.analyze_field_notes(input_text, catalog, company_info)

    if "error" in result and not result.get("items"):
        raise HTTPException(status_code=422, detail=result["error"])

    return result

@router.post("/process-audio")
@router.post("/process-voice")
async def process_audio_file(
    file: UploadFile = File(...),
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Reçoit le fichier audio brut (WAV / WebM), le transcrit et génère le devis (zéro hallucination)."""
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    audio_bytes = await file.read()

    # 1. Filtre anti-silence
    if not audio_bytes or len(audio_bytes) < 2000:
        raise HTTPException(
            status_code=400,
            detail="Enregistrement trop court ou silencieux. Vérifiez votre micro ou passez à la saisie manuelle."
        )

    # 2. Transcription
    from app.services.voice import transcribe_audio_bytes
    transcribed_text = transcribe_audio_bytes(audio_bytes, filename=file.filename or "recording.wav")

    if not transcribed_text or len(transcribed_text.strip()) < 4:
        raise HTTPException(
            status_code=400,
            detail="Aucune parole détectée dans l'enregistrement. Vérifiez votre micro ou passez à la saisie manuelle."
        )

    # 3. Analyse stricte par le CEO Agent
    catalog, company_info = get_tenant_catalog_and_settings(db, active_tenant)
    result = ceo_agent.analyze_field_notes(transcribed_text, catalog, company_info)

    if "error" in result and not result.get("items"):
        raise HTTPException(status_code=422, detail=result["error"])

    result["transcribed_text"] = transcribed_text
    return result

@router.post("/process-file")
@router.post("/process-document")
@router.post("/process-image")
async def process_uploaded_document_or_photo(
    file: UploadFile = File(...),
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """
    Extrait les données d'un document (PDF, photo de carnet, scan de devis papier)
    et génère le devis structuré sans hallucination.
    """
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    file_bytes = await file.read()
    filename = (file.filename or "").lower()
    content_type = (file.content_type or "").lower()

    if not file_bytes or len(file_bytes) < 100:
        raise HTTPException(status_code=400, detail="Fichier vide ou illisible.")

    extracted_text = ""

    # 1. Si c'est un PDF
    if filename.endswith(".pdf") or "pdf" in content_type:
        extracted_text = extract_text_from_pdf(file_bytes)
    # 2. Si c'est une image / photo de chantier
    elif any(filename.endswith(ext) for ext in [".png", ".jpg", ".jpeg", ".webp", ".heic", ".bmp"]) or "image" in content_type:
        extracted_text = extract_text_from_image(file_bytes, filename=filename)
    else:
        # Tentative textuelle générique
        try:
            extracted_text = file_bytes.decode("utf-8", errors="ignore")
        except Exception:
            extracted_text = ""

    if not extracted_text or len(extracted_text.strip()) < 5:
        raise HTTPException(
            status_code=422,
            detail="Impossible d'extraire le texte de ce document. Veuillez vous assurer que la photo est bien nette ou passer à la saisie manuelle."
        )

    # 3. Analyse avec le catalogue & paramètres de l'artisan
    catalog, company_info = get_tenant_catalog_and_settings(db, active_tenant)
    result = ceo_agent.analyze_field_notes(extracted_text, catalog, company_info)

    # Si le CEOAgent n'a pas trouvé de correspondance exacte dans le catalogue, tenter l'extraction structurée de lignes
    if not result.get("items"):
        structured_lines = parse_structured_quote_lines(extracted_text, default_hourly_rate=company_info.get("hourly_rate_ht", 65.0))
        if structured_lines:
            result["items"] = structured_lines
            result.pop("error", None)

    if not result.get("items") and "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])

    result["extracted_text"] = extracted_text
    result["filename"] = file.filename
    return result
