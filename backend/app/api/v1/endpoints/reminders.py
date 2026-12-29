import uuid
import logging
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, UUID4
from app.core.database import get_db
from app.models import Reminder, ReminderStatus, Invoice, Client, Tenant
from app.services.email import send_email_with_attachment
from app.services.pdf_generator import generate_financial_pdf
from app.core.auth import get_current_tenant_id

logger = logging.getLogger(__name__)
router = APIRouter()

class ApproveReminderRequest(BaseModel):
    custom_message: Optional[str] = None
    custom_subject: Optional[str] = None

@router.get("", summary="Lister les relances (brouillons & envoyées)")
def list_reminders(
    tenant_id: str = Depends(get_current_tenant_id),
    status_filter: Optional[ReminderStatus] = Query(None),
    db: Session = Depends(get_db)
):
    query = db.query(Reminder).filter(Reminder.tenant_id == tenant_id)
    if status_filter:
        query = query.filter(Reminder.status == status_filter)
    
    reminders = query.order_by(Reminder.created_at.desc()).all()
    results = []
    for r in reminders:
        results.append({
            "id": str(r.id),
            "invoice_id": str(r.invoice_id),
            "level": r.level.value if r.level else None,
            "status": r.status.value if r.status else None,
            "subject": r.subject,
            "body": r.body,
            "recipient_email": r.recipient_email,
            "prepared_by_agent": r.prepared_by_agent,
            "sent_at": r.sent_at.isoformat() if r.sent_at else None,
            "created_at": r.created_at.isoformat() if r.created_at else None
        })
    return results

@router.post("/{reminder_id}/approve", summary="Human-in-the-Loop : Valider et envoyer la relance par email avec PDF")
def approve_reminder(reminder_id: UUID4, payload: ApproveReminderRequest, db: Session = Depends(get_db)):
    rem = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not rem:
        raise HTTPException(status_code=404, detail="Relance introuvable")

    if payload.custom_message:
        rem.body = payload.custom_message
    if payload.custom_subject:
        rem.subject = payload.custom_subject

    # Récupérer la facture et générer le PDF attaché
    pdf_bytes = None
    pdf_filename = None
    inv = db.query(Invoice).filter(Invoice.id == rem.invoice_id).first()
    
    if inv:
        client = db.query(Client).filter(Client.id == inv.client_id).first()
        tenant = db.query(Tenant).filter(Tenant.id == inv.tenant_id).first()
        company_info = {
            "name": getattr(tenant, "name", "Marc Plomberie Chauffage SARL"),
            "address": "Zone Artisanale des Moulins",
            "postal_code": "75011",
            "city": "Paris",
            "siret": "849 321 456 00018",
            "email": "contact@marc-plomberie.fr",
            "phone": "06 12 34 56 78"
        }
        client_info = {
            "name": client.company_name or f"{client.first_name or ''} {client.last_name or ''}".strip() if client else "Client Particulier",
            "address": client.address or "Adresse de facturation",
            "postal_code": client.postal_code or "",
            "city": client.city or "",
            "email": client.email or rem.recipient_email
        }
        pdf_bytes = generate_financial_pdf(
            doc_type="FACTURE",
            doc_number=inv.invoice_number,
            issue_date=inv.issue_date.strftime("%d/%m/%Y") if inv.issue_date else datetime.now().strftime("%d/%m/%Y"),
            due_or_validity_date=inv.due_date.strftime("%d/%m/%Y") if inv.due_date else "30 jours",
            company_info=company_info,
            client_info=client_info,
            amount_ht=inv.amount_ht_cents / 100.0,
            amount_tva=inv.vat_amount_cents / 100.0,
            amount_ttc=inv.amount_ttc_cents / 100.0,
            tva_rate=float(inv.vat_rate)
        )
        pdf_filename = f"{inv.invoice_number}.pdf"

    # Envoi de l'email avec pièce jointe
    send_email_with_attachment(
        recipient_email=rem.recipient_email,
        subject=rem.subject,
        body_text=rem.body,
        attachment_bytes=pdf_bytes,
        attachment_filename=pdf_filename
    )

    rem.status = ReminderStatus.envoyee
    rem.approved_at = datetime.now(timezone.utc)
    rem.sent_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(rem)

    logger.info(f"Relance {rem.id} validée et expédiée au client {rem.recipient_email}.")
    return {
        "message": f"Relance expédiée avec succès à {rem.recipient_email}",
        "reminder_id": str(rem.id),
        "status": rem.status.value,
        "sent_at": rem.sent_at.isoformat()
    }

@router.post("/{reminder_id}/cancel", summary="Annuler une relance")
def cancel_reminder(reminder_id: UUID4, db: Session = Depends(get_db)):
    rem = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not rem:
        raise HTTPException(status_code=404, detail="Relance introuvable")

    rem.status = ReminderStatus.annulee
    db.commit()
    db.refresh(rem)

    return {
        "message": "Relance annulée.",
        "reminder_id": str(rem.id),
        "status": rem.status.value
    }
