import pathlib

backend_dir = pathlib.Path.cwd()
if backend_dir.name != "backend" and (backend_dir / "backend").exists():
    backend_dir = backend_dir / "backend"

routers_dir = backend_dir / "app" / "routers"

# 1. ROUTEUR INVOICES (Sérialisation robuste)
invoices_code = """from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime
from app.database import get_db
from app.models import Invoice
from app.services.pdf_generator import generate_french_invoice_pdf

router = APIRouter(prefix="/api/v1/invoices", tags=["Invoices"])

@router.get("/")
def get_invoices(tenant_id: UUID, db: Session = Depends(get_db)):
    invoices = db.query(Invoice).filter(Invoice.tenant_id == tenant_id).order_by(Invoice.created_at.desc()).all()
    results = []
    for inv in invoices:
        num = getattr(inv, "number", None) or getattr(inv, "invoice_number", f"FAC-{str(inv.id)[:6]}")
        results.append({
            "id": str(inv.id),
            "number": num,
            "invoice_number": num,
            "client_name": getattr(inv, "client_name", "Client"),
            "total_ht": float(getattr(inv, "total_ht", 0.0) or 0.0),
            "total_tva": float(getattr(inv, "total_tva", 0.0) or 0.0),
            "total_ttc": float(getattr(inv, "total_ttc", 0.0) or 0.0),
            "due_date": inv.due_date.isoformat() if getattr(inv, "due_date", None) else None,
            "is_paid": bool(getattr(inv, "is_paid", False)),
            "created_at": inv.created_at.isoformat() if getattr(inv, "created_at", None) else datetime.utcnow().isoformat()
        })
    return results

@router.post("/{invoice_id}/pay")
def pay_invoice(invoice_id: UUID, db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Facture introuvable")
    inv.is_paid = True
    db.commit()
    return {"status": "success"}

@router.get("/{invoice_id}/pdf")
def get_invoice_pdf(invoice_id: UUID, db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Facture introuvable")
    pdf_buffer = generate_french_invoice_pdf(inv, {
        "name": "Marc Plomberie SARL",
        "address": "12 rue de la Paix, 75001 Paris",
        "siret": "834 123 456 00012",
        "tva_intra": "FR 32 834123456",
        "iban": "FR76 3000 4000 1234 5678 9012 345"
    })
    return Response(content=pdf_buffer.getvalue(), media_type="application/pdf")
"""
(routers_dir / "invoices.py").write_text(invoices_code, encoding="utf-8")
print("[OK] app/routers/invoices.py mis à jour avec sérialisation native.")

# 2. ROUTEUR QUOTES (Sérialisation robuste)
quotes_code = """from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime
from app.database import get_db
from app.models import Quote, Invoice
from app.services.pdf_generator import generate_french_invoice_pdf

router = APIRouter(prefix="/api/v1/quotes", tags=["Quotes"])

@router.get("/")
def get_quotes(tenant_id: UUID, db: Session = Depends(get_db)):
    quotes = db.query(Quote).filter(Quote.tenant_id == tenant_id).order_by(Quote.created_at.desc()).all()
    results = []
    for q in quotes:
        num = getattr(q, "number", None) or getattr(q, "quote_number", f"DEV-{str(q.id)[:6]}")
        results.append({
            "id": str(q.id),
            "number": num,
            "quote_number": num,
            "client_name": getattr(q, "client_name", "Client"),
            "total_ht": float(getattr(q, "total_ht", 0.0) or 0.0),
            "total_tva": float(getattr(q, "total_tva", 0.0) or 0.0),
            "total_ttc": float(getattr(q, "total_ttc", 0.0) or 0.0),
            "status": getattr(q, "status", "en_attente") or "en_attente",
            "created_at": q.created_at.isoformat() if getattr(q, "created_at", None) else datetime.utcnow().isoformat()
        })
    return results

@router.post("/{quote_id}/convert-to-invoice")
def convert_to_invoice(quote_id: UUID, db: Session = Depends(get_db)):
    quote = db.query(Quote).filter(Quote.id == quote_id).first()
    if not quote:
        raise HTTPException(status_code=404, detail="Devis non trouvé")
    
    quote_num = getattr(quote, "number", None) or getattr(quote, "quote_number", "DEV-001")
    new_inv = Invoice(
        tenant_id=quote.tenant_id,
        number=quote_num.replace("DEV", "FAC"),
        client_name=quote.client_name,
        client_id=getattr(quote, "client_id", None),
        total_ht=quote.total_ht,
        total_tva=quote.total_tva,
        total_ttc=quote.total_ttc,
        due_date=datetime.utcnow(),
        is_paid=False
    )
    quote.status = "converti"
    db.add(new_inv)
    db.commit()
    return {"status": "success", "invoice_id": str(new_inv.id)}

@router.get("/{quote_id}/pdf")
def get_quote_pdf(quote_id: UUID, db: Session = Depends(get_db)):
    quote = db.query(Quote).filter(Quote.id == quote_id).first()
    if not quote:
        raise HTTPException(status_code=404, detail="Devis introuvable")
    pdf_buffer = generate_french_invoice_pdf(quote, {
        "name": "Marc Plomberie SARL",
        "address": "12 rue de la Paix, 75001 Paris",
        "siret": "834 123 456 00012",
        "tva_intra": "FR 32 834123456",
        "iban": "FR76 3000 4000 1234 5678 9012 345"
    })
    return Response(content=pdf_buffer.getvalue(), media_type="application/pdf")
"""
(routers_dir / "quotes.py").write_text(quotes_code, encoding="utf-8")
print("[OK] app/routers/quotes.py mis à jour avec sérialisation native.")

# 3. ROUTEUR REMINDERS (Sérialisation robuste)
reminders_code = """from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime
from app.database import get_db
from app.models import Reminder, Invoice, Client, ReminderStatus
from app.services.email import send_reminder_email
from app.services.pdf_generator import generate_french_invoice_pdf

router = APIRouter(prefix="/api/v1/reminders", tags=["Reminders"])

@router.get("/")
def get_reminders(tenant_id: UUID, db: Session = Depends(get_db)):
    reminders = db.query(Reminder).filter(Reminder.tenant_id == tenant_id).order_by(Reminder.created_at.desc()).all()
    results = []
    for r in reminders:
        lvl = r.level.value if hasattr(r.level, "value") else str(r.level)
        st = r.status.value if hasattr(r.status, "value") else str(r.status)
        results.append({
            "id": str(r.id),
            "invoice_id": str(r.invoice_id),
            "level": lvl,
            "status": st,
            "content": r.content or "",
            "created_at": r.created_at.isoformat() if getattr(r, "created_at", None) else datetime.utcnow().isoformat()
        })
    return results

@router.post("/{reminder_id}/approve")
def approve_and_send_reminder(reminder_id: UUID, db: Session = Depends(get_db)):
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="Relance introuvable")

    invoice = db.query(Invoice).filter(Invoice.id == reminder.invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Facture associée introuvable")

    client = None
    if getattr(invoice, "client_id", None):
        client = db.query(Client).filter(Client.id == invoice.client_id).first()
    if not client and getattr(invoice, "client_name", None):
        client = db.query(Client).filter(Client.tenant_id == invoice.tenant_id, Client.name == invoice.client_name).first()

    recipient_email = client.email if client and client.email else "client.defaut@exemple.fr"

    pdf_buffer = generate_french_invoice_pdf(invoice, {
        "name": "Marc Plomberie SARL",
        "address": "12 rue de la Paix, 75001 Paris",
        "siret": "834 123 456 00012",
        "tva_intra": "FR 32 834123456",
        "iban": "FR76 3000 4000 1234 5678 9012 345"
    })

    email_result = send_reminder_email(
        to_email=recipient_email,
        client_name=invoice.client_name,
        invoice_number=getattr(invoice, "number", "FAC-001"),
        amount_ttc=invoice.total_ttc,
        content=reminder.content,
        pdf_bytes=pdf_buffer.getvalue()
    )

    reminder.status = ReminderStatus.envoyee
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
    reminder.status = ReminderStatus.annulee
    db.commit()
    return {"status": "success"}
"""
(routers_dir / "reminders.py").write_text(reminders_code, encoding="utf-8")
print("[OK] app/routers/reminders.py mis à jour avec sérialisation native.")

print("\n>>> Félicitations : Les routes retournent désormais du JSON natif 100% garanti !")
