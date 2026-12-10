import logging
import uuid
from typing import Dict, Any
from sqlalchemy.orm import Session
from app.models import Reminder, ReminderLevel, ReminderStatus, Tenant, Invoice, Client

logger = logging.getLogger(__name__)

def run_followup_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Follow-up Agent: Prépare un brouillon de relance."""
    logger.info("Follow-up Agent lance.")

    db: Session = state["db"]
    tenant_id = uuid.UUID(str(state["tenant_id"]))
    data = state.get("extracted_data", {})
    client_name = data.get("client_name", "Client")
    doc_num = data.get("document_number", "Facture")
    ttc = float(data.get("amount_ttc", 0.0))
    due_date = state.get("due_date", "echeance")

    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    company_name = getattr(tenant, "name", "Votre Artisan")

    invoice_id_str = state.get("financial_entity_id")
    invoice = None
    if invoice_id_str and state.get("entity_type") == "invoice":
        invoice = db.query(Invoice).filter(Invoice.id == uuid.UUID(invoice_id_str)).first()
    
    if not invoice:
        invoice = db.query(Invoice).filter(Invoice.tenant_id == tenant_id).first()

    recipient_email = "client@example.com"
    if invoice and invoice.client_id:
        client = db.query(Client).filter(Client.id == invoice.client_id).first()
        if client and client.email:
            recipient_email = client.email

    subject = f"Rappel : Reglement facture {doc_num}"
    message_body = f"Bonjour {client_name},\n\nSauf erreur de notre part, nous n'avons pas encore recu le reglement de la facture {doc_num} d'un montant de {ttc:.2f} EUR TTC, arrivee a echeance le {due_date}.\n\nMerci de bien vouloir proceder a son reglement dans les meilleurs delais.\n\nCordialement,\n{company_name}"

    state["reminder_draft"] = message_body
    state["reminder_status"] = ReminderStatus.brouillon.value

    if invoice:
        reminder = Reminder(
            tenant_id=tenant_id,
            invoice_id=invoice.id,
            level=ReminderLevel.R1,
            status=ReminderStatus.brouillon,
            subject=subject,
            body=message_body,
            recipient_email=recipient_email,
            prepared_by_agent=True
        )
        db.add(reminder)
        db.commit()
        db.refresh(reminder)
        state["reminder_id"] = str(reminder.id)
        logger.info(f"Relance creee (ID: {reminder.id})")

    return state
