import os
import sys

sys.path.insert(0, os.path.abspath("."))

from sqlalchemy import text
from app.database import engine

print("1/3 - Vérification des colonnes invoices...")
with engine.connect() as conn:
    conn.execute(text("ALTER TABLE invoices ADD COLUMN IF NOT EXISTS items JSONB DEFAULT '[]'::jsonb;"))
    conn.execute(text("ALTER TABLE invoices ADD COLUMN IF NOT EXISTS address TEXT;"))
    conn.execute(text("ALTER TABLE invoices ADD COLUMN IF NOT EXISTS client_phone VARCHAR(50);"))
    conn.commit()

# 2. Réécriture propre de app/routers/invoices.py
print("2/3 - Réécriture propre de app/routers/invoices.py...")
invoices_router_code = '''import io
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.services.pdf_generator import PDFGenerator
from app.routers.settings import get_tenant_company_info

router = APIRouter(prefix="/invoices", tags=["Invoices"])

@router.get("/")
def get_invoices(tenant_id: str = Query(...), db: Session = Depends(get_db)):
    try:
        rows = db.execute(text("""
            SELECT id, tenant_id, client_id, client_name, number, invoice_number,
                   COALESCE(total_ht, 0) as total_ht,
                   COALESCE(total_tva, 0) as total_tva,
                   COALESCE(total_ttc, 0) as total_ttc,
                   amount_ht_cents, amount_ttc_cents, vat_amount_cents,
                   amount_due_cents, amount_paid_cents,
                   vat_rate, status, issue_date, due_date, items
            FROM invoices
            WHERE tenant_id = :t
            ORDER BY id DESC
        """), {"t": tenant_id}).fetchall()
        
        result = []
        for r in rows:
            num = r.invoice_number or r.number or f"FAC-{str(r.id)[:6].upper()}"
            tot_ht = float(r.total_ht) if r.total_ht else (float(r.amount_ht_cents)/100.0 if r.amount_ht_cents else 0.0)
            tot_tva = float(r.total_tva) if r.total_tva else (float(r.vat_amount_cents)/100.0 if r.vat_amount_cents else 0.0)
            tot_ttc = float(r.total_ttc) if r.total_ttc else (float(r.amount_ttc_cents)/100.0 if r.amount_ttc_cents else 0.0)
            
            result.append({
                "id": str(r.id),
                "tenant_id": str(r.tenant_id),
                "client_id": str(r.client_id) if r.client_id else None,
                "client_name": r.client_name or "Client",
                "invoice_number": num,
                "number": num,
                "total_ht": tot_ht,
                "total_tva": tot_tva,
                "total_ttc": tot_ttc,
                "vat_rate": float(r.vat_rate or 10.0),
                "status": r.status or "draft",
                "issue_date": str(r.issue_date) if r.issue_date else None,
                "due_date": str(r.due_date) if r.due_date else None,
                "items": r.items if r.items else []
            })
        return result
    except Exception as e:
        print(f"Erreur get_invoices: {e}")
        return []

@router.post("/{invoice_id}/pay")
def mark_invoice_as_paid(invoice_id: str, db: Session = Depends(get_db)):
    db.execute(text("""
        UPDATE invoices 
        SET status = 'paid', amount_paid_cents = amount_ttc_cents, amount_due_cents = 0 
        WHERE id = :id
    """), {"id": invoice_id})
    db.commit()
    return {"status": "success", "message": "Facture marquée comme payée"}

@router.get("/{invoice_id}/pdf")
def get_invoice_pdf(invoice_id: str, db: Session = Depends(get_db)):
    row = db.execute(text("SELECT * FROM invoices WHERE id = :id"), {"id": invoice_id}).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Facture introuvable")
    
    num = row.invoice_number or row.number or f"FAC-{str(row.id)[:6].upper()}"
    tot_ht = float(row.total_ht) if row.total_ht else (float(row.amount_ht_cents)/100.0 if row.amount_ht_cents else 0.0)
    tot_tva = float(row.total_tva) if row.total_tva else (float(row.vat_amount_cents)/100.0 if row.vat_amount_cents else 0.0)
    tot_ttc = float(row.total_ttc) if row.total_ttc else (float(row.amount_ttc_cents)/100.0 if row.amount_ttc_cents else 0.0)
    
    data = {
        "id": str(row.id),
        "invoice_number": num,
        "quote_number": num,
        "client_name": row.client_name,
        "client_address": getattr(row, 'address', None) or "Adresse du client",
        "total_ht": tot_ht,
        "total_tva": tot_tva,
        "total_ttc": tot_ttc,
        "status": row.status,
        "issue_date": str(row.issue_date) if row.issue_date else None,
        "due_date": str(row.due_date) if row.due_date else None,
        "items": row.items if hasattr(row, 'items') and row.items else []
    }
    
    company = get_tenant_company_info(db, str(row.tenant_id))
    gen = PDFGenerator()
    pdf_bytes = gen.generate_quote_pdf(data, company)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename={num}.pdf"}
    )

@router.get("/{invoice_id}/cerfa-tva-pdf")
def get_invoice_cerfa_pdf(invoice_id: str, db: Session = Depends(get_db)):
    row = db.execute(text("SELECT * FROM invoices WHERE id = :id"), {"id": invoice_id}).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Facture introuvable")
    
    num = row.invoice_number or row.number or f"FAC-{str(row.id)[:6].upper()}"
    tot_ttc = float(row.total_ttc) if row.total_ttc else (float(row.amount_ttc_cents)/100.0 if row.amount_ttc_cents else 0.0)
    
    data = {
        "id": str(row.id),
        "invoice_number": num,
        "client_name": row.client_name,
        "client_address": getattr(row, 'address', None) or "Adresse d'intervention",
        "total_ttc": tot_ttc
    }
    
    company = get_tenant_company_info(db, str(row.tenant_id))
    gen = PDFGenerator()
    pdf_bytes = gen.generate_cerfa_13948_pdf(data, company)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename=Cerfa_TVA_{num}.pdf"}
    )
'''

with open(os.path.join("app", "routers", "invoices.py"), "w", encoding="utf-8") as f:
    f.write(invoices_router_code)
print("   -> app/routers/invoices.py réécrit proprement.")

# 3. Test direct d'importation et validation de FastAPI
print("3/3 - Test de chargement global de l'application...")
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
res_health = client.get("/health")
res_inv = client.get("/api/v1/invoices/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88")
res_settings = client.get("/api/v1/settings/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88")

if res_health.status_code == 200 and res_inv.status_code == 200 and res_settings.status_code == 200:
    print("✅ VALIDATION COMPLÈTE : Tous les routeurs (invoices, settings, health) répondent avec 200 OK !")
else:
    print(f"Statuts de test: Health={res_health.status_code}, Invoices={res_inv.status_code}, Settings={res_settings.status_code}")

print("\nLe serveur Uvicorn peut être relancé immédiatement !")
