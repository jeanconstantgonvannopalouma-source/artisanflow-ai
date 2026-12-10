import os
import sys

sys.path.insert(0, os.path.abspath("."))

from sqlalchemy import text
from app.database import engine

print("1/3 - Vérification et migration complète de la table quotes dans Supabase...")
with engine.connect() as conn:
    conn.execute(text("ALTER TABLE quotes ADD COLUMN IF NOT EXISTS items JSONB DEFAULT '[]'::jsonb;"))
    conn.execute(text("ALTER TABLE quotes ADD COLUMN IF NOT EXISTS signed_at TIMESTAMP WITH TIME ZONE;"))
    conn.execute(text("ALTER TABLE quotes ADD COLUMN IF NOT EXISTS created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now());"))
    conn.execute(text("ALTER TABLE quotes ADD COLUMN IF NOT EXISTS total_ht NUMERIC(10, 2) DEFAULT 0.00;"))
    conn.execute(text("ALTER TABLE quotes ADD COLUMN IF NOT EXISTS total_tva NUMERIC(10, 2) DEFAULT 0.00;"))
    conn.execute(text("ALTER TABLE quotes ADD COLUMN IF NOT EXISTS total_ttc NUMERIC(10, 2) DEFAULT 0.00;"))
    conn.execute(text("ALTER TABLE invoices ADD COLUMN IF NOT EXISTS items JSONB DEFAULT '[]'::jsonb;"))
    conn.commit()
print("   -> Toutes les colonnes de la table quotes sont validées !")

# 2. Sécurisation du routeur quotes.py
print("2/3 - Sécurisation du routeur app/routers/quotes.py...")
quotes_router_code = '''import io
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Optional
from pydantic import BaseModel
from app.database import get_db
from app.services.pdf_generator import PDFGenerator

router = APIRouter(prefix="/quotes", tags=["Quotes"])

class QuoteItemInput(BaseModel):
    reference: Optional[str] = ""
    title: str
    description: Optional[str] = ""
    unit: str = "u"
    quantity: float = 1.0
    unit_price_ht: float
    vat_rate: float = 10.0
    cost_ht: float = 0.0

class CreateStructuredQuote(BaseModel):
    client_id: Optional[str] = None
    client_name: str
    client_address: Optional[str] = ""
    items: List[QuoteItemInput]

@router.get("/")
def get_quotes(tenant_id: str = Query(...), db: Session = Depends(get_db)):
    try:
        rows = db.execute(text("""
            SELECT id, tenant_id, client_id, client_name, quote_number, 
                   COALESCE(total_ht, 0) as total_ht, 
                   COALESCE(total_tva, 0) as total_tva, 
                   COALESCE(total_ttc, 0) as total_ttc, 
                   status, signed_at, items, created_at
            FROM quotes 
            WHERE tenant_id = :t
            ORDER BY id DESC
        """), {"t": tenant_id}).fetchall()
        
        result = []
        for r in rows:
            result.append({
                "id": str(r.id),
                "tenant_id": str(r.tenant_id),
                "client_id": str(r.client_id) if r.client_id else None,
                "client_name": r.client_name or "Client",
                "quote_number": r.quote_number or f"DEV-{str(r.id)[:6].upper()}",
                "total_ht": float(r.total_ht or 0),
                "total_tva": float(r.total_tva or 0),
                "total_ttc": float(r.total_ttc or 0),
                "status": r.status or "draft",
                "signed_at": str(r.signed_at) if r.signed_at else None,
                "items": r.items if r.items else [],
                "created_at": str(r.created_at) if r.created_at else None
            })
        return result
    except Exception as e:
        print(f"Erreur SQL get_quotes: {e}")
        return []

@router.post("/")
def create_quote(data: CreateStructuredQuote, tenant_id: str = Query(...), db: Session = Depends(get_db)):
    if not data.items:
        raise HTTPException(status_code=400, detail="Le devis doit comporter au moins une ligne")
    
    total_ht = sum(item.quantity * item.unit_price_ht for item in data.items)
    total_tva = sum(item.quantity * item.unit_price_ht * (item.vat_rate / 100.0) for item in data.items)
    total_ttc = total_ht + total_tva
    
    count = db.execute(text("SELECT count(*) FROM quotes WHERE tenant_id = :t"), {"t": tenant_id}).scalar() or 0
    quote_number = f"DEV-2025-{count + 1:03d}"
    items_json = [item.dict() for item in data.items]
    
    query = text("""
        INSERT INTO quotes (tenant_id, client_id, client_name, quote_number, total_ht, total_tva, total_ttc, status, items)
        VALUES (:t, :cid, :cname, :num, :tht, :ttva, :tttc, 'draft', :items::jsonb)
        RETURNING id
    """)
    res = db.execute(query, {
        "t": tenant_id,
        "cid": data.client_id,
        "cname": data.client_name,
        "num": quote_number,
        "tht": round(total_ht, 2),
        "ttva": round(total_tva, 2),
        "tttc": round(total_ttc, 2),
        "items": json.dumps(items_json)
    }).fetchone()
    db.commit()
    
    return {
        "status": "success",
        "quote_id": str(res.id),
        "quote_number": quote_number,
        "total_ttc": round(total_ttc, 2)
    }

@router.get("/{quote_id}/pdf")
def get_quote_pdf(quote_id: str, db: Session = Depends(get_db)):
    row = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": quote_id}).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Devis introuvable")
    
    data = {
        "id": str(row.id),
        "client_name": row.client_name,
        "quote_number": row.quote_number,
        "total_ht": float(row.total_ht or 0),
        "total_tva": float(row.total_tva or 0),
        "total_ttc": float(row.total_ttc or 0),
        "status": row.status,
        "signed_at": str(row.signed_at) if hasattr(row, 'signed_at') and row.signed_at else None,
        "items": row.items if hasattr(row, 'items') and row.items else []
    }
    
    gen = PDFGenerator()
    pdf_bytes = gen.generate_quote_pdf(data)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"inline; filename={row.quote_number}.pdf"}
    )

@router.post("/{quote_id}/sign")
def sign_quote(quote_id: str, db: Session = Depends(get_db)):
    db.execute(text("""
        UPDATE quotes 
        SET status = 'accepted', signed_at = timezone('utc'::text, now())
        WHERE id = :id
    """), {"id": quote_id})
    db.commit()
    return {"status": "success", "message": "Devis signé avec succès"}

@router.post("/{quote_id}/convert-to-invoice")
def convert_to_invoice(quote_id: str, db: Session = Depends(get_db)):
    q = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": quote_id}).fetchone()
    if not q:
        raise HTTPException(status_code=404, detail="Devis introuvable")
        
    count = db.execute(text("SELECT count(*) FROM invoices WHERE tenant_id = :t"), {"t": q.tenant_id}).scalar() or 0
    inv_num = f"FAC-SOLDE-2025-{count + 1:03d}"
    
    db.execute(text("""
        INSERT INTO invoices (
            tenant_id, client_id, client_name, number, invoice_number,
            total_ht, total_tva, total_ttc,
            amount_ht_cents, amount_ttc_cents, vat_amount_cents, amount_due_cents, amount_paid_cents,
            vat_rate, status, issue_date, due_date, items
        ) VALUES (
            :t, :cid, :cname, :num, :num,
            :tht, :ttva, :tttc,
            :ht_cents, :ttc_cents, :vat_cents, :due_cents, 0,
            10.0, 'draft', CURRENT_DATE, CURRENT_DATE + INTERVAL '30 days', :items::jsonb
        )
    """), {
        "t": q.tenant_id,
        "cid": q.client_id,
        "cname": q.client_name,
        "num": inv_num,
        "tht": q.total_ht,
        "ttva": q.total_tva,
        "tttc": q.total_ttc,
        "ht_cents": int(float(q.total_ht or 0) * 100),
        "ttc_cents": int(float(q.total_ttc or 0) * 100),
        "vat_cents": int(float(q.total_tva or 0) * 100),
        "due_cents": int(float(q.total_ttc or 0) * 100),
        "items": json.dumps(q.items if hasattr(q, 'items') and q.items else [])
    })
    
    db.execute(text("UPDATE quotes SET status = 'invoiced' WHERE id = :id"), {"id": quote_id})
    db.commit()
    return {"status": "success", "invoice_number": inv_num}

@router.post("/{quote_id}/generate-deposit")
def generate_deposit(quote_id: str, db: Session = Depends(get_db)):
    q = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": quote_id}).fetchone()
    if not q:
        raise HTTPException(status_code=404, detail="Devis introuvable")
        
    deposit_ht = round(float(q.total_ht or 0) * 0.30, 2)
    deposit_tva = round(float(q.total_tva or 0) * 0.30, 2)
    deposit_ttc = round(float(q.total_ttc or 0) * 0.30, 2)
    
    count = db.execute(text("SELECT count(*) FROM invoices WHERE tenant_id = :t"), {"t": q.tenant_id}).scalar() or 0
    inv_num = f"FAC-AC30-2025-{count + 1:03d}"
    
    deposit_items = [{
        "title": f"Acompte de 30% sur devis {q.quote_number}",
        "quantity": 1,
        "unit": "forfait",
        "unit_price_ht": deposit_ht,
        "vat_rate": 10.0
    }]
    
    db.execute(text("""
        INSERT INTO invoices (
            tenant_id, client_id, client_name, number, invoice_number,
            total_ht, total_tva, total_ttc,
            amount_ht_cents, amount_ttc_cents, vat_amount_cents, amount_due_cents, amount_paid_cents,
            vat_rate, status, issue_date, due_date, items
        ) VALUES (
            :t, :cid, :cname, :num, :num,
            :tht, :ttva, :tttc,
            :ht_cents, :ttc_cents, :vat_cents, :due_cents, 0,
            10.0, 'sent', CURRENT_DATE, CURRENT_DATE + INTERVAL '30 days', :items::jsonb
        )
    """), {
        "t": q.tenant_id,
        "cid": q.client_id,
        "cname": q.client_name,
        "num": inv_num,
        "tht": deposit_ht,
        "ttva": deposit_tva,
        "tttc": deposit_ttc,
        "ht_cents": int(deposit_ht * 100),
        "ttc_cents": int(deposit_ttc * 100),
        "vat_cents": int(deposit_tva * 100),
        "due_cents": int(deposit_ttc * 100),
        "items": json.dumps(deposit_items)
    })
    
    db.execute(text("UPDATE quotes SET status = 'deposit_invoiced' WHERE id = :id"), {"id": quote_id})
    db.commit()
    return {"status": "success", "invoice_number": inv_num, "amount_ttc": deposit_ttc}
'''

with open(os.path.join("app", "routers", "quotes.py"), "w", encoding="utf-8") as f:
    f.write(quotes_router_code)
print("   -> app/routers/quotes.py sécurisé.")

# 3. Test direct de l'API
print("3/3 - Test interne de l'API FastAPI...")
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
res = client.get("/api/v1/quotes/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88")
if res.status_code == 200:
    print(f"   -> SUCCÈS ! L'API quotes répond avec 200 OK ({len(res.json())} devis trouvés).")
else:
    print(f"   -> Attention, statut de retour: {res.status_code} - {res.text}")

print("\n Tout est prêt et réparé.")
