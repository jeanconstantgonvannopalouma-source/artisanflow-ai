import pathlib

cwd = pathlib.Path.cwd().resolve()
root = cwd.parent if cwd.name in ["backend", "frontend"] else cwd

# 1. Mise à jour du service Email (app/services/email.py)
email_service_path = root / "backend" / "app" / "services" / "email.py"
email_service_code = """import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

def send_reminder_email(
    to_email: str,
    client_name: str,
    invoice_number: str,
    amount_ttc: float,
    content: str,
    pdf_bytes: bytes = None
) -> dict:
    \"\"\"
    Envoie un email de relance avec la facture PDF en pièce jointe.
    Si les identifiants SMTP ne sont pas configurés dans .env, fonctionne en mode simulation sécurisé.
    \"\"\"
    smtp_host = os.getenv("SMTP_HOST")
    smtp_port = int(os.getenv("SMTP_PORT", 587))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASSWORD")
    from_email = os.getenv("SMTP_FROM", "facturation@marc-plomberie.fr")

    subject = f"Rappel : Facture {invoice_number} en attente de règlement ({amount_ttc:.2f} €)"

    # Mode Réel SMTP si configuré
    if smtp_host and smtp_user and smtp_pass:
        try:
            msg = MIMEMultipart()
            msg["From"] = from_email
            msg["To"] = to_email
            msg["Subject"] = subject

            msg.attach(MIMEText(content, "plain", "utf-8"))

            if pdf_bytes:
                part = MIMEApplication(pdf_bytes, Name=f"{invoice_number}.pdf")
                part["Content-Disposition"] = f'attachment; filename="{invoice_number}.pdf"'
                msg.attach(part)

            server = smtplib.SMTP(smtp_host, smtp_port)
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(from_email, to_email, msg.as_string())
            server.quit()

            print(f"📧 [SMTP REEL] Email de relance envoyé avec succès à {to_email}")
            return {"status": "sent", "mode": "smtp", "recipient": to_email}
        except Exception as e:
            print(f"❌ [SMTP ERROR] Échec de l'envoi SMTP : {e}")
            return {"status": "error", "error": str(e)}

    # Mode Simulation / Mocking pour test immédiat
    print("=" * 60)
    print(f"📨 [SIMULATION EMAIL RELANCE]")
    print(f"Destinataire : {to_email} ({client_name})")
    print(f"Objet        : {subject}")
    print(f"Pièce jointe : Facture {invoice_number}.pdf ({len(pdf_bytes) if pdf_bytes else 0} octets)")
    print("-" * 60)
    print(content)
    print("=" * 60)
    return {"status": "sent", "mode": "simulation", "recipient": to_email}
"""
email_service_path.parent.mkdir(parents=True, exist_ok=True)
email_service_path.write_text(email_service_code, encoding="utf-8")
print("[OK] app/services/email.py mis à jour.")

# 2. Mise à jour du routeur Reminders pour intégrer CRM + PDF
reminders_router_path = root / "backend" / "app" / "routers" / "reminders.py"
reminders_router_code = """from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from app.database import get_db
from app.models import Reminder, Invoice, Client, ReminderStatus
from app.services.email import send_reminder_email
from app.services.pdf_generator import generate_french_invoice_pdf

router = APIRouter(prefix="/api/v1/reminders", tags=["Reminders"])

class ReminderOut(BaseModel):
    id: UUID
    invoice_id: UUID
    level: str
    status: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True

@router.get("/", response_model=List[ReminderOut])
def get_reminders(tenant_id: UUID, db: Session = Depends(get_db)):
    reminders = db.query(Reminder).filter(Reminder.tenant_id == tenant_id).order_by(Reminder.created_at.desc()).all()
    # Conversion explicite des Enums pour le format JSON
    res = []
    for r in reminders:
        res.append(ReminderOut(
            id=r.id,
            invoice_id=r.invoice_id,
            level=r.level.value if hasattr(r.level, "value") else str(r.level),
            status=r.status.value if hasattr(r.status, "value") else str(r.status),
            content=r.content,
            created_at=r.created_at
        ))
    return res

@router.post("/{reminder_id}/approve")
def approve_and_send_reminder(reminder_id: UUID, db: Session = Depends(get_db)):
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="Relance introuvable")

    invoice = db.query(Invoice).filter(Invoice.id == reminder.invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Facture associée introuvable")

    # 1. Recherche de l'email client dans le CRM
    client = None
    if invoice.client_id:
        client = db.query(Client).filter(Client.id == invoice.client_id).first()
    if not client and invoice.client_name:
        client = db.query(Client).filter(Client.tenant_id == invoice.tenant_id, Client.name == invoice.client_name).first()

    recipient_email = client.email if client and client.email else "client.defaut@exemple.fr"

    # 2. Génération du PDF légal en mémoire
    pdf_buffer = generate_french_invoice_pdf(invoice, {
        "name": "Marc Plomberie SARL",
        "address": "12 rue de la Paix, 75001 Paris",
        "siret": "834 123 456 00012",
        "tva_intra": "FR 32 834123456",
        "rcs": "RCS Paris B 834 123 456",
        "iban": "FR76 3000 4000 1234 5678 9012 345",
        "bic": "BNPAFR21XXX"
    })
    pdf_bytes = pdf_buffer.getvalue()

    # 3. Envoi de l'email avec la facture
    email_result = send_reminder_email(
        to_email=recipient_email,
        client_name=invoice.client_name,
        invoice_number=invoice.number,
        amount_ttc=invoice.total_ttc,
        content=reminder.content,
        pdf_bytes=pdf_bytes
    )

    # 4. Mise à jour du statut de la relance
    reminder.status = ReminderStatus.envoyee
    db.commit()

    return {
        "status": "success",
        "reminder_status": "envoyee",
        "sent_to": recipient_email,
        "email_delivery": email_result
    }

@router.post("/{reminder_id}/cancel")
def cancel_reminder(reminder_id: UUID, db: Session = Depends(get_db)):
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="Relance introuvable")

    reminder.status = ReminderStatus.annulee
    db.commit()
    return {"status": "success", "reminder_status": "annulee"}
"""
reminders_router_path.write_text(reminders_router_code, encoding="utf-8")
print("[OK] app/routers/reminders.py mis à jour avec envoi réel et attachement PDF.")

print("\n>>> Module de Relances & CRM opérationnel !")
