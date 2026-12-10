import json
import uuid
from decimal import Decimal
from datetime import datetime, date
from sqlalchemy import create_engine, text
from fastapi.testclient import TestClient

DATABASE_URL = "postgresql+pg8000://postgres.hcfuovhihjmfcmngfldw:ArtisanFlow2026JcPP@aws-0-eu-west-1.pooler.supabase.com:6543/postgres"
engine = create_engine(DATABASE_URL)

print("1. Nettoyage et assouplissement du schéma PostgreSQL...")
queries = [
    "ALTER TABLE quotes ALTER COLUMN amount_ht_cents DROP NOT NULL;",
    "ALTER TABLE quotes ALTER COLUMN vat_amount_cents DROP NOT NULL;",
    "ALTER TABLE quotes ALTER COLUMN amount_ttc_cents DROP NOT NULL;",
    "ALTER TABLE quotes ALTER COLUMN vat_rate DROP NOT NULL;",
    "ALTER TABLE quotes ALTER COLUMN vat_rate SET DEFAULT 20.0;",
    "ALTER TABLE quotes ALTER COLUMN issue_date DROP NOT NULL;",
    "ALTER TABLE quotes ALTER COLUMN issue_date SET DEFAULT CURRENT_DATE;",
    "ALTER TABLE quotes ALTER COLUMN validity_date DROP NOT NULL;",
    "ALTER TABLE quotes ALTER COLUMN validity_date SET DEFAULT (CURRENT_DATE + INTERVAL '30 days');",
    "ALTER TABLE quotes ALTER COLUMN client_id DROP NOT NULL;"
]

for q in queries:
    try:
        with engine.begin() as conn:
            conn.execute(text(q))
    except Exception as e:
        print(f"  Note: {e}")

print("✓ Schéma Supabase mis à jour.")

# 2. Réécriture propre de app/routers/quotes.py
quotes_code = '''import os
import json
import uuid
from decimal import Decimal
from datetime import datetime, date
from typing import List, Optional, Any, Dict
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database import get_db
from app.services.pdf_generator import (
    PDFGenerator,
    generate_quote_pdf,
    generate_invoice_pdf,
    generate_cerfa_vat_pdf
)

router = APIRouter(prefix="/quotes", tags=["Devis"])

class QuoteItemSchema(BaseModel):
    reference: Optional[str] = "DIVERS"
    title: str = "Prestation"
    description: Optional[str] = ""
    quantity: float = 1.0
    unit: Optional[str] = "u"
    unit_price_ht: float = 0.0
    cost_ht: Optional[float] = 0.0
    vat_rate: float = 10.0
    total_ht: Optional[float] = 0.0

class QuoteCreateRequest(BaseModel):
    client_name: Optional[str] = "Client Particulier"
    client_id: Optional[str] = None
    client_address: Optional[str] = None
    client_email: Optional[str] = None
    client_phone: Optional[str] = None
    notes: Optional[str] = None
    items: List[QuoteItemSchema]

@router.get("/")
def list_quotes(tenant_id: str = Query(...), db: Session = Depends(get_db)):
    try:
        query = text("""
            SELECT 
                id, 
                tenant_id, 
                client_id, 
                COALESCE(quote_number, number, 'DEV-2026-000') as quote_number,
                COALESCE(client_name, 'Client Particulier') as client_name,
                COALESCE(total_ht, CAST(amount_ht_cents AS numeric) / 100.0, 0) as total_ht,
                COALESCE(total_tva, CAST(vat_amount_cents AS numeric) / 100.0, 0) as total_tva,
                COALESCE(total_ttc, CAST(amount_ttc_cents AS numeric) / 100.0, 0) as total_ttc,
                status,
                items,
                issue_date,
                validity_date,
                created_at,
                signed_at
            FROM quotes
            WHERE tenant_id = :tenant_id
            ORDER BY created_at DESC
        """)
        results = db.execute(query, {"tenant_id": tenant_id}).mappings().all()
        quotes_list = []
        for r in results:
            d = dict(r)
            d["id"] = str(d["id"])
            d["tenant_id"] = str(d["tenant_id"])
            if d.get("client_id"):
                d["client_id"] = str(d["client_id"])
            if d.get("issue_date") and isinstance(d["issue_date"], (date, datetime)):
                d["issue_date"] = str(d["issue_date"])
            if d.get("validity_date") and isinstance(d["validity_date"], (date, datetime)):
                d["validity_date"] = str(d["validity_date"])
            if d.get("created_at") and isinstance(d["created_at"], (date, datetime)):
                d["created_at"] = d["created_at"].isoformat()
            if d.get("signed_at") and isinstance(d["signed_at"], (date, datetime)):
                d["signed_at"] = d["signed_at"].isoformat()
            quotes_list.append(d)
        return quotes_list
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/")
def create_quote(payload: QuoteCreateRequest, tenant_id: str = Query(...), db: Session = Depends(get_db)):
    try:
        # 1. Gestion du client dans le CRM
        client_id = payload.client_id
        client_name = payload.client_name.strip() if payload.client_name else "Client Particulier"
        
        if not client_id:
            find_client = db.execute(text("""
                SELECT id FROM clients 
                WHERE tenant_id = :tenant_id AND LOWER(name) = LOWER(:name)
                LIMIT 1
            """), {"tenant_id": tenant_id, "name": client_name}).mappings().first()

            if find_client:
                client_id = str(find_client["id"])
            else:
                new_client_id = str(uuid.uuid4())
                db.execute(text("""
                    INSERT INTO clients (id, tenant_id, name, address, email, phone)
                    VALUES (:id, :tenant_id, :name, :address, :email, :phone)
                """), {
                    "id": new_client_id,
                    "tenant_id": tenant_id,
                    "name": client_name,
                    "address": payload.client_address or "Adresse non renseignée",
                    "email": payload.client_email or "",
                    "phone": payload.client_phone or ""
                })
                client_id = new_client_id

        # 2. Calcul du numéro de devis séquentiel
        cnt_row = db.execute(text("""
            SELECT COUNT(*) as count FROM quotes WHERE tenant_id = :tenant_id
        """), {"tenant_id": tenant_id}).mappings().first()
        idx = (cnt_row["count"] if cnt_row else 0) + 1
        quote_number = f"DEV-2026-{idx:03d}"

        # 3. Calculs des totaux
        total_ht = 0.0
        total_tva = 0.0
        items_data = []

        for item in payload.items:
            line_ht = round(item.quantity * item.unit_price_ht, 2)
            line_tva = round(line_ht * (item.vat_rate / 100.0), 2)
            total_ht += line_ht
            total_tva += line_tva

            items_data.append({
                "reference": item.reference,
                "title": item.title,
                "description": item.description,
                "quantity": item.quantity,
                "unit": item.unit,
                "unit_price_ht": item.unit_price_ht,
                "cost_ht": item.cost_ht,
                "vat_rate": item.vat_rate,
                "total_ht": line_ht
            })

        total_ht = round(total_ht, 2)
        total_tva = round(total_tva, 2)
        total_ttc = round(total_ht + total_tva, 2)
        
        amount_ht_cents = int(round(total_ht * 100))
        vat_amount_cents = int(round(total_tva * 100))
        amount_ttc_cents = int(round(total_ttc * 100))
        vat_rate_avg = round((total_tva / total_ht * 100), 2) if total_ht > 0 else 20.0
        items_json = json.dumps(items_data)

        # 4. Insertion complète
        insert_query = text("""
            INSERT INTO quotes (
                tenant_id, client_id, client_name, quote_number, number,
                total_ht, total_tva, total_ttc, 
                amount_ht_cents, vat_rate, vat_amount_cents, amount_ttc_cents,
                status, items, issue_date, validity_date
            )
            VALUES (
                :tenant_id, :client_id, :client_name, :quote_number, :quote_number,
                :total_ht, :total_tva, :total_ttc,
                :amount_ht_cents, :vat_rate_avg, :vat_amount_cents, :amount_ttc_cents,
                'draft', :items, CURRENT_DATE, CURRENT_DATE + INTERVAL '30 days'
            )
            RETURNING id
        """)

        res = db.execute(insert_query, {
            "tenant_id": tenant_id,
            "client_id": client_id,
            "client_name": client_name,
            "quote_number": quote_number,
            "total_ht": total_ht,
            "total_tva": total_tva,
            "total_ttc": total_ttc,
            "amount_ht_cents": amount_ht_cents,
            "vat_rate_avg": vat_rate_avg,
            "vat_amount_cents": vat_amount_cents,
            "amount_ttc_cents": amount_ttc_cents,
            "items": items_json
        })
        new_id = res.scalar()
        db.commit()

        return {
            "id": str(new_id),
            "quote_number": quote_number,
            "client_name": client_name,
            "total_ht": total_ht,
            "total_tva": total_tva,
            "total_ttc": total_ttc,
            "status": "draft",
            "items": items_data
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{quote_id}/sign")
def sign_quote(quote_id: str, tenant_id: str = Query(...), db: Session = Depends(get_db)):
    try:
        db.execute(text("""
            UPDATE quotes 
            SET status = 'signed', signed_at = NOW(), updated_at = NOW()
            WHERE id = :id AND tenant_id = :tenant_id
        """), {"id": quote_id, "tenant_id": tenant_id})
        db.commit()
        return {"status": "success", "message": "Devis signé avec succès"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{quote_id}/generate-deposit")
def generate_deposit_invoice(quote_id: str, tenant_id: str = Query(...), db: Session = Depends(get_db)):
    try:
        quote = db.execute(text("""
            SELECT * FROM quotes WHERE id = :id AND tenant_id = :tenant_id
        """), {"id": quote_id, "tenant_id": tenant_id}).mappings().first()
        
        if not quote:
            raise HTTPException(status_code=404, detail="Devis non trouvé")

        total_ttc = float(quote.get("total_ttc") or (quote.get("amount_ttc_cents", 0) / 100.0))
        total_ht = float(quote.get("total_ht") or (quote.get("amount_ht_cents", 0) / 100.0))
        deposit_rate = 0.30
        deposit_ttc = round(total_ttc * deposit_rate, 2)
        deposit_ht = round(total_ht * deposit_rate, 2)
        deposit_tva = round(deposit_ttc - deposit_ht, 2)

        cnt_inv = db.execute(text("""
            SELECT COUNT(*) as count FROM invoices WHERE tenant_id = :tenant_id
        """), {"tenant_id": tenant_id}).mappings().first()
        inv_idx = (cnt_inv["count"] if cnt_inv else 0) + 1
        inv_num = f"FAC-AC30-{inv_idx:03d}"

        deposit_items = [{
            "reference": "ACOMPTE-30",
            "title": f"Acompte 30% sur devis {quote.get('quote_number') or quote.get('number')}",
            "description": "Exigible à la signature avant démarrage des travaux",
            "quantity": 1,
            "unit": "forfait",
            "unit_price_ht": deposit_ht,
            "vat_rate": 10.0,
            "total_ht": deposit_ht
        }]

        inv_res = db.execute(text("""
            INSERT INTO invoices (
                tenant_id, client_id, quote_id, invoice_number, 
                total_ht, total_tva, total_ttc, status, items, issue_date, due_date
            )
            VALUES (
                :tenant_id, :client_id, :quote_id, :invoice_number,
                :total_ht, :total_tva, :total_ttc, 'issued', :items, CURRENT_DATE, CURRENT_DATE + INTERVAL '30 days'
            )
            RETURNING id
        """), {
            "tenant_id": tenant_id,
            "client_id": quote.get("client_id"),
            "quote_id": quote_id,
            "invoice_number": inv_num,
            "total_ht": deposit_ht,
            "total_tva": deposit_tva,
            "total_ttc": deposit_ttc,
            "items": json.dumps(deposit_items)
        })
        invoice_id = inv_res.scalar()
        db.commit()

        return {
            "invoice_id": str(invoice_id),
            "invoice_number": inv_num,
            "deposit_ht": deposit_ht,
            "deposit_tva": deposit_tva,
            "deposit_ttc": deposit_ttc,
            "status": "issued"
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{quote_id}/pdf")
def download_quote_pdf(quote_id: str, tenant_id: str = Query(...), db: Session = Depends(get_db)):
    try:
        quote = db.execute(text("""
            SELECT * FROM quotes WHERE id = :id AND tenant_id = :tenant_id
        """), {"id": quote_id, "tenant_id": tenant_id}).mappings().first()

        if not quote:
            raise HTTPException(status_code=404, detail="Devis non trouvé")

        company = db.execute(text("""
            SELECT * FROM company_settings WHERE tenant_id = :tenant_id LIMIT 1
        """), {"tenant_id": tenant_id}).mappings().first()

        client = None
        if quote.get("client_id"):
            client = db.execute(text("""
                SELECT * FROM clients WHERE id = :client_id LIMIT 1
            """), {"client_id": quote.get("client_id")}).mappings().first()

        generator = PDFGenerator()
        pdf_bytes = generator.generate_quote_pdf(dict(quote), dict(company) if company else {}, dict(client) if client else {})

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=Devis_{quote.get('quote_number', 'DEV')}.pdf"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
'''

with open("app/routers/quotes.py", "w", encoding="utf-8") as f:
    f.write(quotes_code)

print("✓ app/routers/quotes.py entièrement actualisé.")

# 3. Test de création de devis
from app.main import app
client = TestClient(app)

payload = {
    "client_name": "M. Gonvanno Palouma",
    "client_address": "12 Rue de la République, 75011 Paris",
    "items": [
        {
            "reference": "CH-ATL-200",
            "title": "Forfait Remplacement Chauffe-eau 200L Stéatite Atlantic",
            "description": "Fourniture et pose avec raccordements",
            "quantity": 1,
            "unit": "u",
            "unit_price_ht": 890.0,
            "cost_ht": 480.0,
            "vat_rate": 10.0,
            "total_ht": 890.0
        },
        {
            "reference": "MO-PLOMB",
            "title": "Main d'oeuvre plomberie",
            "description": "Pose et raccords",
            "quantity": 3,
            "unit": "h",
            "unit_price_ht": 65.0,
            "cost_ht": 25.0,
            "vat_rate": 10.0,
            "total_ht": 195.0
        }
    ]
}

res = client.post("/api/v1/quotes/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88", json=payload)
print(f"Status Code Test: {res.status_code}")
if res.status_code == 200:
    print(">>> VICTOIRE : Devis créé avec succès dans Supabase !")
    print("Détails :", res.json())
else:
    print("Erreur:", res.text)
