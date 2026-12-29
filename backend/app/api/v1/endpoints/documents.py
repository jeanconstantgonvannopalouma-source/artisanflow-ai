import io
import os
import uuid
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from sqlalchemy.orm import Session
from pydantic import BaseModel, UUID4
from app.core.database import get_db
from app.models import Document, DocumentCategory
from app.agents.orchestrator import orchestrator_app
from app.agents.document_agent import extract_text_from_pdf, run_document_agent_image
from app.services.voice import transcribe_audio_bytes
from app.core.auth import get_current_tenant_id

logger = logging.getLogger(__name__)
router = APIRouter()

class ProcessTextRequest(BaseModel):
    tenant_id: UUID4
    original_filename: str = "facture_artisan.txt"
    text_content: str
    category: Optional[str] = "facture"

@router.post("/process-voice", summary="Dicter une note vocale depuis le chantier (Whisper AI ➔ 5 Agents)")
async def process_voice_document(
    tenant_id: UUID4 = Form(...),
    category: Optional[str] = Form("facture"),
    audio_file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Reçoit un enregistrement audio (micro smartphone/PC), le transcrit avec Whisper et exécute les 5 agents."""
    contents = await audio_file.read()
    filename = audio_file.filename or "vocal_artisan.wav"
    
    # 1. Transcription Audio avec Whisper
    transcribed_text = transcribe_audio_bytes(contents, filename)
    logger.info(f"Texte dicté transcrit : {transcribed_text}")

    # 2. Sauvegarde du Document en BDD
    category_val = DocumentCategory.devis if "devis" in (category or "").lower() else DocumentCategory.facture
    doc = Document(
        tenant_id=tenant_id,
        original_filename=filename,
        mime_type=audio_file.content_type or "audio/wav",
        file_size_bytes=len(contents),
        storage_path=f"voice/{tenant_id}/{filename}",
        source="voice_dictation",
        category=category_val
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # 3. Exécution du Pipeline des 5 Agents IA
    initial_state = {
        "document_id": str(doc.id),
        "tenant_id": str(doc.tenant_id),
        "raw_text": transcribed_text,
        "db": db
    }

    try:
        final_state = orchestrator_app.invoke(initial_state)
        return {
            "status": "success",
            "transcription": transcribed_text,
            "document_id": str(doc.id),
            "filename": filename,
            "quality_status": final_state.get("quality_status"),
            "quality_details": final_state.get("quality_details"),
            "extracted_data": final_state.get("extracted_data"),
            "financial_entity_id": final_state.get("financial_entity_id"),
            "due_date": final_state.get("due_date"),
            "reminder_id": final_state.get("reminder_id"),
            "reminder_status": final_state.get("reminder_status")
        }
    except Exception as e:
        logger.exception("Erreur lors de l'exécution du pipeline sur note vocale")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur d'exécution: {str(e)}"
        )

@router.post("/upload", summary="Téléverser et traiter un fichier réel (PDF, Image, Scan)")
async def upload_document(
    tenant_id: UUID4 = Form(...),
    category: Optional[str] = Form("facture"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    contents = await file.read()
    filename = file.filename or "upload.bin"
    mime_type = file.content_type or "application/octet-stream"
    file_size = len(contents)

    raw_text = ""
    extracted_override = None

    if mime_type == "application/pdf" or filename.lower().endswith(".pdf"):
        raw_text = extract_text_from_pdf(contents)
        if not raw_text:
            raw_text = f"Document PDF : {filename}"
    elif mime_type.startswith("image/") or filename.lower().endswith((".jpg", ".jpeg", ".png")):
        try:
            extracted_override = run_document_agent_image(contents, mime_type)
            raw_text = f"Image {filename} analysée par Vision IA"
        except Exception as e:
            raw_text = f"Facture image {filename}"
    else:
        try:
            raw_text = contents.decode("utf-8")
        except UnicodeDecodeError:
            raw_text = contents.decode("latin-1", errors="ignore")

    category_val = DocumentCategory.devis if "devis" in (category or "").lower() else DocumentCategory.facture
    doc = Document(
        tenant_id=tenant_id,
        original_filename=filename,
        mime_type=mime_type,
        file_size_bytes=file_size,
        storage_path=f"uploads/{tenant_id}/{filename}",
        source="upload",
        category=category_val
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    initial_state = {
        "document_id": str(doc.id),
        "tenant_id": str(doc.tenant_id),
        "raw_text": raw_text,
        "db": db
    }

    if extracted_override:
        initial_state["extracted_data"] = extracted_override

    try:
        final_state = orchestrator_app.invoke(initial_state)
        return {
            "status": "success",
            "document_id": str(doc.id),
            "filename": filename,
            "mime_type": mime_type,
            "quality_status": final_state.get("quality_status"),
            "quality_details": final_state.get("quality_details"),
            "extracted_data": final_state.get("extracted_data"),
            "financial_entity_id": final_state.get("financial_entity_id"),
            "due_date": final_state.get("due_date"),
            "reminder_id": final_state.get("reminder_id"),
            "reminder_status": final_state.get("reminder_status")
        }
    except Exception as e:
        logger.exception("Erreur lors de l'exécution du pipeline multi-agents sur fichier uploadé")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur d'exécution: {str(e)}"
        )

@router.post("/process-text", summary="Traiter un document textuel via les 5 agents")
def process_text_document(payload: ProcessTextRequest, db: Session = Depends(get_db)):
    category_val = DocumentCategory.devis if "devis" in payload.category.lower() else DocumentCategory.facture

    doc = Document(
        tenant_id=payload.tenant_id,
        original_filename=payload.original_filename,
        mime_type="text/plain",
        file_size_bytes=len(payload.text_content.encode("utf-8")),
        storage_path="local/text_import",
        source="manual",
        category=category_val
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    initial_state = {
        "document_id": str(doc.id),
        "tenant_id": str(doc.tenant_id),
        "raw_text": payload.text_content,
        "db": db
    }

    try:
        final_state = orchestrator_app.invoke(initial_state)
        return {
            "status": "success",
            "document_id": str(doc.id),
            "quality_status": final_state.get("quality_status"),
            "quality_details": final_state.get("quality_details"),
            "extracted_data": final_state.get("extracted_data"),
            "financial_entity_id": final_state.get("financial_entity_id"),
            "due_date": final_state.get("due_date"),
            "reminder_id": final_state.get("reminder_id"),
            "reminder_status": final_state.get("reminder_status")
        }
    except Exception as e:
        logger.exception("Erreur lors de l'exécution du pipeline multi-agents")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur d'exécution des agents: {str(e)}"
        )

@router.get("", summary="Lister tous les documents d'un tenant")
def list_documents(
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    docs = db.query(Document).filter(Document.tenant_id == tenant_id).order_by(Document.created_at.desc()).all()
    return [
        {
            "id": str(d.id),
            "original_filename": d.original_filename,
            "category": d.category.value if d.category else None,
            "mime_type": d.mime_type,
            "file_size_bytes": d.file_size_bytes,
            "created_at": d.created_at.isoformat() if d.created_at else None
        }
        for d in docs
    ]
