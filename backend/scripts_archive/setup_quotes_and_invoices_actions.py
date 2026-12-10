# backend/setup_quotes_and_invoices_actions.py
from pathlib import Path
from sqlalchemy import text
from app.database import engine, SessionLocal
from app.models import Quote, Invoice, Client, Reminder

print("=" * 60)
print("CONFIGURATION DES ACTIONS DEVIS ➔ FACTURE & ACTIONS FINANCIERES")
print("=" * 60)

# 1. Mise à jour complète de app/routers/quotes.py
quotes_router_path = Path("app/routers/quotes.py")
quotes_code = '''from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from uuid import UUID, uuid4
from datetime import datetime, timedelta, date
from app.database import get_db
from app.models import Quote, Invoice, Client, Reminder
from app.services.pdf_generator import generate_french_invoice_pdf

router = APIRouter(prefix="/quotes", tags=["quotes"])

@router.get("/")
def list_quotes(tenant_id: UUID = Query(...), db: Session = Depends(get_db)):
    quotes = db.query(Quote).filter(Quote.tenant_id == tenant_id).order_by(Quote.created_at.desc()).all()
    results = []
    for q in quotes:
        num = getattr(q, "number", None) or getattr(q, "quote_number", "DEVIS")
        client_name = getattr(q, "client_name", "Client")
        total_ht = float(getattr(q, "total_ht", 0.0) or (getattr(q, "amount_ht_cents", 0) / 100.0) or 0.0)
        total_tva = float(getattr(q, "total_tva", 0.0) or (getattr(q, "vat_amount_cents", 0) / 100.0) or 0.0)
        total_ttc = float(getattr(q, "total_ttc", 0.0) or (getattr(q, "amount_ttc_cents", 0) / 100.0) or 0.0)
        status = str(getattr(q, "status", "draft"))

        results.append({
            "id": str(q.id),
            "number": num,
            "quote_number": num,
            "client_name": client_name,
            "total_ht": total_ht,
            "total_tva": total_tva,
            "total_ttc": total_ttc,
            "status": status,
            "issue_date": str(getattr(q, "issue_date", "")),
            "validity_date": str(getattr(q, "validity_date", "")),
            "created_at": q.created_at.isoformat() if q.created_at else None
        })
    return results

@router.post("/{quote_id}/convert-to-invoice")
def convert_quote_to_invoice(quote_id: UUID, db: Session = Depends(get_db)):
    quote = db.query(Quote).filter(Quote.id == quote_id).first()
    if not quote:
        raise HTTPException(status_code=404, detail="Devis non trouvé")

    # 1. Marquer le devis comme converti / accepté
    quote.status = "converted"

    # 2. Création de la facture correspondante
    inv_num = f"FACT-{datetime.now().strftime('%y%m')}-{uuid4().hex[:4].upper()}"
    today = date.today()
    due = today + timedelta(days=30)
    
    total_ht = float(getattr(quote, "total_ht", 0.0) or (getattr(quote, "amount_ht_cents", 0) / 100.0))
    total_tva = float(getattr(quote, "total_tva", 0.0) or (getattr(quote, "vat_amount_cents", 0) / 100.0))
    total_ttc = float(getattr(quote, "total_ttc", 0.0) or (getattr(quote, "amount_ttc_cents", 0) / 100.0))
    
    ht_cents = int(round(total_ht * 100))
    tva_cents = int(round(total_tva * 100))
    ttc_cents = int(round(total_ttc * 100))

    new_invoice = Invoice(
        id=uuid4(),
        tenant_id=quote.tenant_id,
        client_id=quote.client_id,
        client_name=quote.client_name,
        number=inv_num,
        invoice_number=inv_num,
        total_ht=total_ht,
        total_tva=total_tva,
        total_ttc=total_ttc,
        amount_ht_cents=ht_cents,
        vat_amount_cents=tva_cents,
        amount_ttc_cents=ttc_cents,
        amount_paid_cents=0,
        amount_due_cents=ttc_cents,
        vat_rate=getattr(quote, "vat_rate", 10.0) or 10.0,
        issue_date=today,
        due_date=due,
        status="sent",
        is_paid=False
    )
    db.add(new_invoice)

    # 3. Création automatique de la relance R1 brouillon
    client = db.query(Client).filter(Client.id == quote.client_id).first() if quote.client_id else None
    client_email = client.email if client else "client@example.com"
    reminder_msg = f"Bonjour {quote.client_name}, suite à la validation du devis {getattr(quote, 'number', '')}, votre facture {inv_num} de {total_ttc} € TTC est désormais disponible."
    
    reminder = Reminder(
        id=uuid4(),
        tenant_id=quote.tenant_id,
        invoice_id=new_invoice.id,
        level="R1",
        status="draft",
        recipient_email=client_email,
        content=reminder_msg,
        message=reminder_msg,
        body=reminder_msg,
        subject=f"Facture {inv_num} émise",
        prepared_by_agent=True
    )
    db.add(reminder)
    db.commit()

    return {
        "status": "success",
        "message": f"Devis converti avec succès en Facture {inv_num}",
        "invoice_id": str(new_invoice.id),
        "invoice_number": inv_num,
        "total_ttc": total_ttc
    }

@router.get("/{quote_id}/pdf")
def get_quote_pdf(quote_id: UUID, db: Session = Depends(get_db)):
    quote = db.query(Quote).filter(Quote.id == quote_id).first()
    if not quote:
        raise HTTPException(status_code=404, detail="Devis non trouvé")

    client = db.query(Client).filter(Client.id == quote.client_id).first() if quote.client_id else None
    pdf_bytes = generate_french_invoice_pdf(invoice=quote, client=client)
    
    quote_num = getattr(quote, "number", None) or getattr(quote, "quote_number", "DEVIS")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=DEVIS_{quote_num}.pdf"}
    )
'''
quotes_router_path.write_text(quotes_code, encoding="utf-8")
print("[OK] app/routers/quotes.py mis à jour (Conversion 1-Clic + PDF).")

# 2. Mise à jour complète de app/routers/invoices.py
invoices_router_path = Path("app/routers/invoices.py")
invoices_code = '''from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from uuid import UUID
from app.database import get_db
from app.models import Invoice, Client, Reminder
from app.services.pdf_generator import generate_french_invoice_pdf

router = APIRouter(prefix="/invoices", tags=["invoices"])

@router.get("/")
def list_invoices(tenant_id: UUID = Query(...), db: Session = Depends(get_db)):
    invoices = db.query(Invoice).filter(Invoice.tenant_id == tenant_id).order_by(Invoice.created_at.desc()).all()
    results = []
    for inv in invoices:
        num = getattr(inv, "number", None) or getattr(inv, "invoice_number", "FACT")
        client_name = getattr(inv, "client_name", "Client")
        total_ht = float(getattr(inv, "total_ht", 0.0) or (getattr(inv, "amount_ht_cents", 0) / 100.0) or 0.0)
        total_tva = float(getattr(inv, "total_tva", 0.0) or (getattr(inv, "vat_amount_cents", 0) / 100.0) or 0.0)
        total_ttc = float(getattr(inv, "total_ttc", 0.0) or (getattr(inv, "amount_ttc_cents", 0) / 100.0) or 0.0)
        
        is_paid = getattr(inv, "is_paid", False)
        if not is_paid and hasattr(inv, "status"):
            is_paid = str(inv.status).lower() in ["payee", "payée", "paid"]

        results.append({
            "id": str(inv.id),
            "number": num,
            "invoice_number": num,
            "client_name": client_name,
            "total_ht": total_ht,
            "total_tva": total_tva,
            "total_ttc": total_ttc,
            "is_paid": is_paid,
            "status": "payee" if is_paid else str(getattr(inv, "status", "sent")),
            "due_date": str(getattr(inv, "due_date", "")),
            "issue_date": str(getattr(inv, "issue_date", "")),
            "created_at": inv.created_at.isoformat() if inv.created_at else None
        })
    return results

@router.post("/{invoice_id}/pay")
def mark_invoice_as_paid(invoice_id: UUID, db: Session = Depends(get_db)):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Facture non trouvée")

    invoice.is_paid = True
    invoice.status = "payee"
    
    total_cents = int(getattr(invoice, "amount_ttc_cents", 0) or (getattr(invoice, "total_ttc", 0.0) * 100))
    invoice.amount_paid_cents = total_cents
    invoice.amount_due_cents = 0

    # Annuler automatiquement toute relance en attente liée à cette facture
    db.query(Reminder).filter(
        Reminder.invoice_id == invoice.id,
        Reminder.status.in_(["draft", "prepared", "pending"])
    ).update({"status": "cancelled"}, synchronize_session=False)

    db.commit()
    return {
        "status": "success",
        "message": f"Facture {getattr(invoice, 'number', '')} marquée comme payée. Relances annulées."
    }

@router.get("/{invoice_id}/pdf")
def get_invoice_pdf(invoice_id: UUID, db: Session = Depends(get_db)):
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Facture non trouvée")

    client = db.query(Client).filter(Client.id == invoice.client_id).first() if invoice.client_id else None
    pdf_bytes = generate_french_invoice_pdf(invoice=invoice, client=client)
    
    inv_num = getattr(invoice, "number", None) or getattr(invoice, "invoice_number", "FACTURE")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=FACTURE_{inv_num}.pdf"}
    )
'''
invoices_router_path.write_text(invoices_code, encoding="utf-8")
print("[OK] app/routers/invoices.py mis à jour (Paiement 1-Clic + PDF).")

# 3. Test de validation en direct
print("\n--- TEST UNITAIRE DE LA CONVERSION & TELECHARGEMENT PDF ---")
from starlette.testclient import TestClient
from app.main import app

client = TestClient(app)
tenant_id = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

# Test 1 : Devis disponible
db = SessionLocal()
sample_quote = db.query(Quote).filter(Quote.tenant_id == tenant_id).first()
if sample_quote:
    print(f"Devis trouvé pour test : {sample_quote.number or sample_quote.quote_number} (ID {sample_quote.id})")
    
    # Test PDF Devis
    res_pdf = client.get(f"/api/v1/quotes/{sample_quote.id}/pdf")
    print(f" -> Téléchargement PDF Devis : HTTP {res_pdf.status_code} ({len(res_pdf.content)} octets reçus)")
    
    # Test Conversion Devis -> Facture
    res_conv = client.post(f"/api/v1/quotes/{sample_quote.id}/convert-to-invoice")
    print(f" -> Conversion Devis ➔ Facture : HTTP {res_conv.status_code} -> {res_conv.json()}")
else:
    print("[NOTE] Aucun devis existant pour le test direct.")

# Test 2 : Facture PDF
sample_inv = db.query(Invoice).filter(Invoice.tenant_id == tenant_id).first()
if sample_inv:
    res_inv_pdf = client.get(f"/api/v1/invoices/{sample_inv.id}/pdf")
    print(f" -> Téléchargement PDF Facture : HTTP {res_inv_pdf.status_code} ({len(res_inv_pdf.content)} octets reçus)")
db.close()