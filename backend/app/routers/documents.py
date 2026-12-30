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

    # 4. Si items est vide mais que project_title ou client_name a ete detecte
    if not result.get("items"):
        proj_title = result.get("project_title") or extracted_text or "Prestation BTP"
        # Chercher des correspondances dans le catalogue
        matched_items = []
        p_lower = proj_title.lower()
        for cat_it in catalog:
            t_low = cat_it.get("title", "").lower()
            if any(w in p_lower for w in ["chauffe-eau", "ballon", "cumulus", "thermodynamique"]) and ("chauffe-eau" in t_low or "ballon" in t_low):
                matched_items.append({
                    "reference": cat_it.get("reference", "PLOMB-01"),
                    "title": cat_it.get("title"),
                    "description": cat_it.get("description", "Fourniture et pose conforme"),
                    "unit": cat_it.get("unit", "u"),
                    "quantity": 1.0,
                    "unit_price_ht": float(cat_it.get("unit_price_ht") or 850.0),
                    "cost_ht": float(cat_it.get("cost_ht") or 450.0),
                    "vat_rate": float(cat_it.get("vat_rate") or default_vat)
                })
            elif any(w in p_lower for w in ["salle de bain", "sanitaire", "douche", "baignoire"]) and ("salle de bain" in t_low or "sanitaire" in t_low or "robinet" in t_low):
                matched_items.append({
                    "reference": cat_it.get("reference", "SDB-01"),
                    "title": cat_it.get("title"),
                    "description": cat_it.get("description", "Rénovation et raccordements"),
                    "unit": cat_it.get("unit", "forfait"),
                    "quantity": 1.0,
                    "unit_price_ht": float(cat_it.get("unit_price_ht") or 1200.0),
                    "cost_ht": float(cat_it.get("cost_ht") or 500.0),
                    "vat_rate": 10.0
                })

        if not matched_items and (result.get("client_name") or len(proj_title) > 5):
            matched_items.append({
                "reference": "PREST-01",
                "title": proj_title[:100],
                "description": "Travaux selon descriptif du document",
                "unit": "forfait",
                "quantity": 1.0,
                "unit_price_ht": hourly_rate * 5.0,
                "cost_ht": hourly_rate * 2.0,
                "vat_rate": 5.5 if "thermodynamique" in p_lower or "éco" in p_lower else default_vat
            })

        if matched_items:
            result["items"] = matched_items
        else:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Impossible de lire les montants ou prestations sur ce document. Veuillez vérifier la netteté du fichier ou passer à la saisie manuelle."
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
