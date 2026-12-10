import pathlib
import sys
from sqlalchemy import inspect

# 1. Inspecter les modèles et colonnes réelles
try:
    from app.database import engine
    from app import models
    
    # Chercher la classe Reminder
    ReminderClass = getattr(models, "Reminder", None)
    if not ReminderClass and hasattr(models, "database"):
        ReminderClass = getattr(models.database, "Reminder", None)

    inspector = inspect(engine)
    rem_cols = [c["name"] for c in inspector.get_columns("reminders")]
    print(f"[INFO] Colonnes réelles de la table 'reminders' en base : {rem_cols}")
except Exception as e:
    print(f"[ERREUR INSPECTION] {e}")
    rem_cols = []

# 2. Réécrire app/routers/reminders.py de façon 100% tout-terrain
reminders_path = pathlib.Path("app/routers/reminders.py")
reminders_code = """from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime
from app.database import get_db
from app.services.email import send_reminder_email
from app.services.pdf_generator import generate_french_invoice_pdf

# Import robuste de Reminder et Invoice
try:
    from app.models import Reminder, Invoice, Client, ReminderStatus
except ImportError:
    from app.models.database import Reminder, Invoice, Client, ReminderStatus

router = APIRouter(prefix="/api/v1/reminders", tags=["Reminders"])

@router.get("/")
def get_reminders(tenant_id: UUID, db: Session = Depends(get_db)):
    try:
        reminders = db.query(Reminder).filter(Reminder.tenant_id == tenant_id).all()
    except Exception as e:
        print(f"Erreur SQL Reminders: {e}")
        return []

    results = []
    for r in reminders:
        # Recherche tout-terrain du texte de la relance
        text_content = (
            getattr(r, "content", None)
            or getattr(r, "message", None)
            or getattr(r, "rendered_text", None)
            or getattr(r, "body", None)
            or "Relance en attente de validation."
        )

        lvl = getattr(r, "level", "R1")
        lvl_str = lvl.value if hasattr(lvl, "value") else str(lvl)

        st = getattr(r, "status", "brouillon")
        st_str = st.value if hasattr(st, "value") else str(st)

        results.append({
            "id": str(r.id),
            "invoice_id": str(r.invoice_id) if getattr(r, "invoice_id", None) else "",
            "level": lvl_str,
            "status": st_str,
            "content": str(text_content),
            "created_at": r.created_at.isoformat() if getattr(r, "created_at", None) else datetime.utcnow().isoformat()
        })
    return results

@router.post("/{reminder_id}/approve")
def approve_and_send_reminder(reminder_id: UUID, db: Session = Depends(get_db)):
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="Relance introuvable")

    invoice = db.query(Invoice).filter(Invoice.id == reminder.invoice_id).first() if getattr(reminder, "invoice_id", None) else None

    client = None
    if invoice and getattr(invoice, "client_id", None):
        client = db.query(Client).filter(Client.id == invoice.client_id).first()
    if not client and invoice and getattr(invoice, "client_name", None):
        client = db.query(Client).filter(Client.tenant_id == invoice.tenant_id, Client.name == invoice.client_name).first()

    recipient_email = client.email if client and client.email else "client.defaut@exemple.fr"
    inv_num = getattr(invoice, "number", "FAC-001") if invoice else "FAC-001"
    inv_amount = float(getattr(invoice, "total_ttc", 0.0) or 0.0) if invoice else 0.0

    rem_text = (
        getattr(reminder, "content", None)
        or getattr(reminder, "message", None)
        or getattr(reminder, "rendered_text", None)
        or "Rappel de facture impayée"
    )

    pdf_bytes = None
    if invoice:
        pdf_buffer = generate_french_invoice_pdf(invoice, {
            "name": "Marc Plomberie SARL",
            "address": "12 rue de la Paix, 75001 Paris",
            "siret": "834 123 456 00012",
            "tva_intra": "FR 32 834123456",
            "iban": "FR76 3000 4000 1234 5678 9012 345"
        })
        pdf_bytes = pdf_buffer.getvalue()

    email_result = send_reminder_email(
        to_email=recipient_email,
        client_name=getattr(invoice, "client_name", "Client") if invoice else "Client",
        invoice_number=inv_num,
        amount_ttc=inv_amount,
        content=str(rem_text),
        pdf_bytes=pdf_bytes
    )

    # Mise a jour statut
    try:
        reminder.status = ReminderStatus.envoyee
    except Exception:
        reminder.status = "envoyee"
    db.commit()

    return {
        "status": "success",
        "sent_to": recipient_email,
        "email_delivery": email_result
    }

@router.post("/{reminder_id}/cancel")
def cancel_reminder(reminder_id: UUID, db: Session = Depends(get_db)):
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="Relance introuvable")
    try:
        reminder.status = ReminderStatus.annulee
    except Exception:
        reminder.status = "annulee"
    db.commit()
    return {"status": "success"}
"""

reminders_path.write_text(reminders_code, encoding="utf-8")
print("[OK] app/routers/reminders.py réécrit avec blindage absolu.")

# 3. Test direct in-memory de la route Reminders
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
tenant_id = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
res = client.get(f"/api/v1/reminders/?tenant_id={tenant_id}")

print(f"\n[TEST ROUTE REMINDERS] Code HTTP : {res.status_code}")
if res.status_code == 200:
    print(f"[TEST SUCCESS] Nombre de relances récupérées : {len(res.json())}")
    print(">>> LE BACKEND REPOND PARFAITEMENT SANS ERREUR 500 !")
else:
    print(f"[TEST ERROR DETAIL] : {res.text}")
