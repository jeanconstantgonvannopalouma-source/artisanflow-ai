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
    Extrait les données d'un document (PDF, photo de carnet, scan de devis papier)
    et génère le devis structuré sans aucun crash SQL.
    """
    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Le document dépasse la limite maximale autorisée de 25 Mo."
        )

    filename = (file.filename or "").lower()
    content_type = (file.content_type or "").lower()

    if not file_bytes or len(file_bytes) < 30:
        raise HTTPException(status_code=400, detail="Fichier vide ou illisible.")

    extracted_text = ""

    # 1. Traitement PDF
    if filename.endswith(".pdf") or "pdf" in content_type:
        extracted_text = extract_text_from_pdf(file_bytes)

    # 2. Traitement Image / Photo de carnet
    elif any(filename.endswith(ext) for ext in [".png", ".jpg", ".jpeg", ".webp", ".heic", ".bmp"]) or "image" in content_type:
        extracted_text = extract_text_from_image(file_bytes, filename=filename)

    else:
        try:
            extracted_text = file_bytes.decode("utf-8", errors="ignore")
        except Exception:
            extracted_text = ""

    catalog, company_info = get_tenant_catalog_and_settings(db, tenant_id)
    hourly_rate = float(company_info.get("hourly_rate_ht") or 65.0)
    vat_rate = float(company_info.get("default_vat_rate") or 10.0)

    # 3. Analyse avec le moteur BTP
    result = {}
    if extracted_text and len(extracted_text.strip()) >= 5:
        result = ceo_agent.analyze_field_notes(extracted_text, catalog, company_info)

        if not result.get("items"):
            structured_lines = parse_structured_quote_lines(extracted_text, default_hourly_rate=hourly_rate)
            if structured_lines:
                result["items"] = structured_lines
                result.pop("error", None)

    # 4. Fallback de sécurité garanti
    if not result.get("items"):
        clean_name = os.path.splitext(file.filename or "document")[0].replace("_", " ").replace("-", " ")
        result = {
            "client_name": "Client Chantier",
            "client_address": "Adresse du chantier à préciser",
            "items": [
                {
                    "reference": "DOC-EXTR",
                    "title": f"Travaux et fournitures selon {clean_name}",
                    "description": "Prestation importée depuis le document téléversé. Lignes et prix ajustables.",
                    "unit": "forfait",
                    "quantity": 1.0,
                    "unit_price_ht": hourly_rate * 4,
                    "cost_ht": round(hourly_rate * 1.6, 2),
                    "vat_rate": vat_rate,
                    "line_total_ht": hourly_rate * 4
                }
            ],
            "total_ht": hourly_rate * 4,
            "total_ttc": round(hourly_rate * 4 * (1 + vat_rate / 100), 2),
            "deposit_percentage": 30.0,
            "deposit_amount": round(hourly_rate * 4 * (1 + vat_rate / 100) * 0.30, 2),
            "extracted_text": extracted_text or f"Document importé : {file.filename}"
        }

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
