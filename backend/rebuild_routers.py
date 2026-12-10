import os
from pathlib import Path

# Chemins
routers_dir = Path("app/routers")
routers_dir.mkdir(parents=True, exist_ok=True)

# 1. Nettoyage de __init__.py pour simplifier les imports
(routers_dir / "__init__.py").write_text("", encoding="utf-8")

# 2. Re-création du routeur DOCUMENTS (Le coeur du système)
documents_code = """from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.database import get_db
from app.agents.ceo_agent import run_artisan_flow
import uuid

router = APIRouter(prefix="/api/v1/documents", tags=["Documents"])

@router.post("/process-text")
async def process_text(text: str = Form(...), tenant_id: str = Form(...), db: Session = Depends(get_db)):
    result = run_artisan_flow(text, uuid.UUID(tenant_id), db)
    return result

@router.post("/upload")
async def upload_document(file: UploadFile = File(...), tenant_id: str = Form(...), db: Session = Depends(get_db)):
    content = await file.read()
    # Simulation d'extraction pour le moment
    result = run_artisan_flow(f"Fichier recu: {file.filename}", uuid.UUID(tenant_id), db)
    return result
"""
(routers_dir / "documents.py").write_text(documents_code, encoding="utf-8")

# 3. Re-création du routeur QUOTES
quotes_code = """from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Quote, Invoice
from uuid import UUID

router = APIRouter(prefix="/api/v1/quotes", tags=["Quotes"])

@router.get("/")
def get_quotes(tenant_id: UUID, db: Session = Depends(get_db)):
    return db.query(Quote).filter(Quote.tenant_id == tenant_id).all()

@router.post("/{quote_id}/convert-to-invoice")
def convert_to_invoice(quote_id: UUID, db: Session = Depends(get_db)):
    quote = db.query(Quote).filter(Quote.id == quote_id).first()
    if quote:
        new_inv = Invoice(
            tenant_id=quote.tenant_id,
            number=quote.number.replace("DEVIS", "FACT"),
            client_name=quote.client_name,
            total_ht=quote.total_ht,
            total_tva=quote.total_tva,
            total_ttc=quote.total_ttc
        )
        quote.status = "converti"
        db.add(new_inv)
        db.commit()
    return {"status": "success"}
"""
(routers_dir / "quotes.py").write_text(quotes_code, encoding="utf-8")

# 4. Re-création du routeur INVOICES
invoices_code = """from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Invoice
from uuid import UUID

router = APIRouter(prefix="/api/v1/invoices", tags=["Invoices"])

@router.get("/")
def get_invoices(tenant_id: UUID, db: Session = Depends(get_db)):
    return db.query(Invoice).filter(Invoice.tenant_id == tenant_id).all()

@router.post("/{invoice_id}/pay")
def pay_invoice(invoice_id: UUID, db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if inv:
        inv.is_paid = True
        db.commit()
    return {"status": "paid"}
"""
(routers_dir / "invoices.py").write_text(invoices_code, encoding="utf-8")

# 5. Re-création du routeur DASHBOARD
dashboard_code = """from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Invoice, Quote
from uuid import UUID
from sqlalchemy import func

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])

@router.get("/metrics")
def get_metrics(tenant_id: UUID, db: Session = Depends(get_db)):
    invoices = db.query(Invoice).filter(Invoice.tenant_id == tenant_id).all()
    ca_ttc = sum(i.total_ttc for i in invoices if i.is_paid)
    due = sum(i.total_ttc for i in invoices if not i.is_paid)
    return {
        "revenue": round(ca_ttc, 2),
        "pending": round(due, 2),
        "quotes_count": db.query(Quote).filter(Quote.tenant_id == tenant_id).count(),
        "alerts": 0
    }
"""
(routers_dir / "dashboard.py").write_text(dashboard_code, encoding="utf-8")

# 6. Re-création du routeur ACCOUNTING
accounting_code = """from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Invoice
from uuid import UUID

router = APIRouter(prefix="/api/v1/accounting", tags=["Accounting"])

@router.get("/export-csv")
def export_accounting(tenant_id: UUID, db: Session = Depends(get_db)):
    invoices = db.query(Invoice).filter(Invoice.tenant_id == tenant_id).all()
    csv_data = "Code Journal;Date;N Facture;Compte;Libelle;Debit;Credit\\n"
    for inv in invoices:
        csv_data += f"VT;{inv.created_at.strftime('%d/%m/%Y')};{inv.number};411000;{inv.client_name};{inv.total_ttc:.2f};0.00\\n"
    return Response(content=csv_data, media_type="text/csv")
"""
(routers_dir / "accounting.py").write_text(accounting_code, encoding="utf-8")

print("✅ Tous les routeurs (documents, quotes, invoices, dashboard, accounting) ont été régénérés !")
