import io
import os
import re
import logging
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database import get_db
from app.core.auth import get_current_tenant_id
from app.agents.ceo_agent import CEOAgent
from app.services.document_parser import (
    extract_text_from_pdf,
    extract_text_from_image,
    parse_structured_quote_lines
)

logger = logging.getLogger("artisanflow.documents")
router = APIRouter(prefix="/documents", tags=["Documents & Ingestion"])

ceo_agent = CEOAgent()
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 Mo

class TextInputSchema(BaseModel):
    raw_text: Optional[str] = None
    text: Optional[str] = None

def get_tenant_catalog_and_settings(db: Session, tenant_id: str):
    """Récupère le catalogue d'articles et les paramètres réels de l'artisan."""
    catalog_sql = text("""
        SELECT reference, title, description, unit,
               COALESCE(unit_price_ht, price_ht, 0.0) as unit_price_ht,
               COALESCE(cost_ht, 0.0) as cost_ht,
               COALESCE(vat_rate, 10.0) as vat_rate
        FROM catalog_items
        WHERE tenant_id = :t OR tenant_id IS NULL
        ORDER BY created_at DESC
        LIMIT 150
    """)
    rows = db.execute(catalog_sql, {"t": tenant_id}).mappings().all()
    catalog = [dict(r) for r in rows]

    # Colonnes 100% alignées avec la table Supabase réelle
    settings_sql = text("""
        SELECT 
            COALESCE(trade, trade_type, 'BTP & Rénovation') as trade,
            COALESCE(hourly_rate_ht, 65.0) as hourly_rate_ht,
            COALESCE(default_vat_rate, 10.0) as default_vat_rate,
            company_name,
            iban
        FROM company_settings
        WHERE tenant_id = :t
        LIMIT 1
    """)
    s_row = db.execute(settings_sql, {"t": tenant_id}).mappings().first()
    company_info = dict(s_row) if s_row else {
        "trade": "Plomberie & Chauffage BTP",
        "hourly_rate_ht": 65.0,
        "default_vat_rate": 10.0
    }
    return catalog, company_info

@router.post("/process-text")
def process_text_notes(
    payload: TextInputSchema,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Analyse les consignes saisies manuellement ou transcrites."""
    raw_text = payload.raw_text or payload.text or ""
    if not raw_text or len(raw_text.strip()) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Le texte transmis est vide ou insuffisant pour générer un devis."
        )

    catalog, company_info = get_tenant_catalog_and_settings(db, tenant_id)
    result = ceo_agent.analyze_field_notes(raw_text, catalog, company_info)

    if not result.get("items") and "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])

    return result

@router.post("/process-file")
@router.post("/process-document")
@router.post("/process-image")
@router.post("/upload")
async def process_uploaded_document_or_photo(
    file: UploadFile = File(...),
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """
    Extrait avec precision les donnees d'un devis, plan ou carnet de chantier (PDF, Image, Scan)
    via Gemini Vision / Claude et rapproche avec le catalogue reel de l'artisan.
    """
    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Le document depasse la limite maximale autorisee de 25 Mo."
        )

    filename = (file.filename or "").lower()
    content_type = (file.content_type or "").lower()

    if not file_bytes or len(file_bytes) < 30:
        raise HTTPException(status_code=400, detail="Fichier vide ou illisible.")

    catalog, company_info = get_tenant_catalog_and_settings(db, tenant_id)
    hourly_rate = float(company_info.get("hourly_rate_ht") or 65.0)
    default_vat = float(company_info.get("default_vat_rate") or 10.0)

    result = {}
    extracted_text = ""

    # 1. Traitement Image / Photo de devis via Vision IA
    if any(filename.endswith(ext) for ext in [".png", ".jpg", ".jpeg", ".webp", ".heic", ".bmp"]) or "image" in content_type:
        vision_res = extract_text_from_image(file_bytes, filename=filename)
        if isinstance(vision_res, dict) and vision_res.get("items"):
            result = vision_res
            extracted_text = vision_res.get("raw_transcription") or ""
        elif isinstance(vision_res, dict) and vision_res.get("raw_transcription"):
            extracted_text = vision_res["raw_transcription"]

    # 2. Traitement PDF
    elif filename.endswith(".pdf") or "pdf" in content_type:
        extracted_text = extract_text_from_pdf(file_bytes)

    # 3. Si du texte a ete extrait sans JSON direct, passage par l'agent CEO
    if not result.get("items") and extracted_text and len(extracted_text.strip()) >= 5:
        result = ceo_agent.analyze_field_notes(extracted_text, catalog, company_info)
        if not result.get("items"):
            structured_lines = parse_structured_quote_lines(extracted_text, default_hourly_rate=hourly_rate)
            if structured_lines:
                result["items"] = structured_lines

    # 4. Si l'analyse IA n'a rien detecte, renvoyer un avertissement clair au lieu d'un devis factice
    if not result.get("items"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Impossible de lire automatiquement les montants ou prestations sur ce document. Veuillez verifier la netteté du fichier ou saisir vos notes manuellement."
        )

    # 5. Calcul precis des totaux et marges reelles
    items = result.get("items", [])
    tot_ht = sum(float(it.get("quantity", 1)) * float(it.get("unit_price_ht", 0)) for it in items)
    tot_tva = sum(float(it.get("quantity", 1)) * float(it.get("unit_price_ht", 0)) * (float(it.get("vat_rate", default_vat)) / 100.0) for it in items)
    tot_ttc = tot_ht + tot_tva
    tot_cost = sum(float(it.get("quantity", 1)) * float(it.get("cost_ht", 0)) for it in items)
    margin_euro = tot_ht - tot_cost
    margin_pct = round((margin_euro / tot_ht) * 100, 1) if tot_ht > 0 else 0.0

    result["total_ht"] = round(tot_ht, 2)
    result["total_tva"] = round(tot_tva, 2)
    result["total_ttc"] = round(tot_ttc, 2)
    result["estimated_cost_ht"] = round(tot_cost, 2)
    result["estimated_margin_euro"] = round(margin_euro, 2)
    result["estimated_margin_rate"] = margin_pct
    result["extracted_text"] = extracted_text
    result["filename"] = file.filename

    return result

@router.post("/process-voice")
async def process_voice_note(
    file: UploadFile = File(...),
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """
    Traite un fichier audio WAV (note vocale enregistrée sur le smartphone).
    Transcrit via SpeechRecognition, puis analysé avec le CEO Agent.
    """
    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Le fichier dépasse la limite maximale autorisée de 25 Mo."
        )

    try:
        from app.services.voice import transcribe_audio_bytes
        raw_text = transcribe_audio_bytes(file_bytes, filename=file.filename or "audio.wav")
    except ImportError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SpeechRecognition n'est pas installé sur le serveur."
        )

    if not raw_text or len(raw_text.strip()) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Aucune parole intelligible détectée dans l'enregistrement audio."
        )

    catalog, company_info = get_tenant_catalog_and_settings(db, tenant_id)
    result = ceo_agent.analyze_field_notes(raw_text, catalog, company_info)

    if not result.get("items") and "error" in result:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=result["error"])

    result["filename"] = file.filename
    result["transcription"] = raw_text
    return result
