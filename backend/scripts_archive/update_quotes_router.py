import os

quotes_py_path = os.path.join("app", "routers", "quotes.py")

code = '''import os
import json
import uuid
from decimal import Decimal
from datetime import datetime, date
from typing import List, Optional, Any, Dict
from fastapi import APIRouter, Depends, HTTPException, Query, Response, Body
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
DEFAULT_TENANT_ID = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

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

class SignRequest(BaseModel):
    signature_data: Optional[str] = None
    signer_name: Optional[str] = None

@router.get("/")
def list_quotes(tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    try:
        tid = tenant_id or DEFAULT_TENANT_ID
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
                signed_at,
                signer_name,
                signature_data
            FROM quotes
            WHERE tenant_id = :tenant_id
            ORDER BY created_at DESC
        """)
        results = db.execute(query, {"tenant_id": tid}).mappings().all()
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

@router.get("/{quote_id}/public")
def get_public_quote(quote_id: str, db: Session = Depends(get_db)):
    """Consultation publique d'un devis pour signature client à distance"""
    quote = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": quote_id}).mappings().first()
    if not quote:
        raise HTTPException(status_code=404, detail="Devis introuvable ou expiré")
        
    tid = quote["tenant_id"]
    company = db.execute(text("SELECT * FROM company_settings WHERE tenant_id = :t LIMIT 1"), {"t": tid}).mappings().first()
    client = None
    if quote["client_id"]:
        client = db.execute(text("SELECT * FROM clients WHERE id = :c LIMIT 1"), {"c": quote["client_id"]}).mappings().first()

    raw_items = quote["items"]
    if isinstance(raw_items, str):
        try:
            parsed_items = json.loads(raw_items)
        except Exception:
            parsed_items = []
    else:
        parsed_items = raw_items or []

    total_ht = float(quote["total_ht"]) if quote["total_ht"] else (float(quote["amount_ht_cents"] or 0) / 100.0)
    total_tva = float(quote["total_tva"]) if quote["total_tva"] else (float(quote["vat_amount_cents"] or 0) / 100.0)
    total_ttc = float(quote["total_ttc"]) if quote["total_ttc"] else (float(quote["amount_ttc_cents"] or 0) / 100.0)

    deposit_30_ttc = round(total_ttc * 0.30, 2)

    return {
        "id": str(quote["id"]),
        "quote_number": quote["quote_number"] or quote["number"] or "DEV-2026",
        "status": quote["status"] or "draft",
        "issue_date": str(quote["issue_date"]) if quote["issue_date"] else None,
        "validity_date": str(quote["validity_date"]) if quote["validity_date"] else None,
        "client_name": quote["client_name"] or (client["name"] if client else "Client Particulier"),
        "client_address": (client["address"] if client else None) or "Sur site",
        "client_phone": client["phone"] if client else "",
        "items": parsed_items,
        "total_ht": round(total_ht, 2),
        "total_tva": round(total_tva, 2),
        "total_ttc": round(total_ttc, 2),
        "deposit_30_ttc": deposit_30_ttc,
        "signed_at": quote["signed_at"].isoformat() if quote["signed_at"] else None,
        "signer_name": quote["signer_name"],
        "signature_data": quote["signature_data"],
        "company": {
            "company_name": company["company_name"] if company else "Artisan BTP",
            "trade": company["trade"] if company else "Plomberie & Chauffage",
            "siret": company["siret"] if company else "SIRET en cours",
            "decennial_insurance_name": company["decennial_insurance_name"] if company else "AXA Assurances",
            "decennial_policy": company["decennial_policy"] if company else "N° Police Décennale",
            "iban": company["iban"] if company else "",
            "bic": company["bic"] if company else ""
        }
    }

@router.post("/")
def create_quote(payload: QuoteCreateRequest, tenant_id: Optional[str] = Query(None), db: Session = Depends(get_db)):
    try:
        tid = tenant_id or DEFAULT_TENANT_ID
        client_id = payload.client_id
        client_name = payload.client_name.strip() if payload.client_name else "Client Particulier"
        
        if not client_id:
            find_client = db.execute(text("""
                SELECT id FROM clients
                WHERE tenant_id = :tenant_id AND LOWER(name) = LOWER(:name)
                LIMIT 1
            """), {"tenant_id": tid, "name": client_name}).mappings().first()
            if find_client:
                client_id = str(find_client["id"])
            else:
                new_client_id = str(uuid.uuid4())
                db.execute(text("""
                    INSERT INTO clients (id, tenant_id, name, address, email, phone)
                    VALUES (:id, :tenant_id, :name, :address, :email, :phone)
                """), {
                    "id": new_client_id,
                    "tenant_id": tid,
                    "name": client_name,
                    "address": payload.client_address or "Adresse non renseignée",
                    "email": payload.client_email or "",
                    "phone": payload.client_phone or ""
                })
                client_id = new_client_id

        cnt_row = db.execute(text("""
            SELECT COUNT(*) as count FROM quotes WHERE tenant_id = :tenant_id
        """), {"tenant_id": tid}).mappings().first()
        idx = (cnt_row["count"] if cnt_row else 0) + 1
        quote_number = f"DEV-2026-{idx:03d}"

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
        vat_rate_avg = round((total_tva / total_ht * 100), 2) if total_ht > 0 else 10.0
        items_json = json.dumps(items_data)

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
            "tenant_id": tid,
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
def sign_quote(
    quote_id: str,
    payload: Optional[SignRequest] = Body(default=None),
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    try:
        quote = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": quote_id}).mappings().first()
        if not quote:
            raise HTTPException(status_code=404, detail="Devis non trouvé")

        tid = quote["tenant_id"] or tenant_id or DEFAULT_TENANT_ID
        sig_data = payload.signature_data if payload else None
        signer = (payload.signer_name if payload and payload.signer_name else None) or quote["client_name"] or "Client"

        # 1. Mettre à jour le devis en signé
        db.execute(text("""
            UPDATE quotes
            SET status = 'signed',
                signed_at = NOW(),
                signer_name = :signer,
                signature_data = :sig,
                updated_at = NOW()
            WHERE id = :id
        """), {"id": quote_id, "signer": signer, "sig": sig_data})

        # 2. Création automatique de la facture d'acompte de 30% si pas déjà créée
        deposit_info = None
        existing_deposit = db.execute(
            text("SELECT id, invoice_number FROM invoices WHERE quote_id = :qid AND invoice_number LIKE 'FAC-AC30-%' LIMIT 1"),
            {"qid": quote_id}
        ).mappings().first()

        if not existing_deposit:
            total_ttc = float(quote["total_ttc"]) if quote["total_ttc"] else (float(quote["amount_ttc_cents"] or 0) / 100.0)
            total_ht = float(quote["total_ht"]) if quote["total_ht"] else (float(quote["amount_ht_cents"] or 0) / 100.0)
            deposit_ttc = round(total_ttc * 0.30, 2)
            deposit_ht = round(total_ht * 0.30, 2)
            deposit_tva = round(deposit_ttc - deposit_ht, 2)

            cnt_inv = db.execute(text("SELECT COUNT(*) as count FROM invoices WHERE tenant_id = :t"), {"t": str(tid)}).mappings().first()
            inv_idx = (cnt_inv["count"] if cnt_inv else 0) + 1
            inv_num = f"FAC-AC30-{inv_idx:03d}"

            deposit_items = [{
                "reference": "ACOMPTE-30",
                "title": f"Acompte de 30% sur devis validé {quote['quote_number'] or quote['number']}",
                "description": "Exigible à la signature pour réservation du planning et approvisionnement",
                "quantity": 1,
                "unit": "forfait",
                "unit_price_ht": deposit_ht,
                "vat_rate": 10.0,
                "total_ht": deposit_ht
            }]

            inv_res = db.execute(text("""
                INSERT INTO invoices (
                    tenant_id, client_id, quote_id, invoice_number,
                    total_ht, total_tva, total_ttc,
                    amount_ht_cents, vat_amount_cents, amount_ttc_cents,
                    status, items, issue_date, due_date
                )
                VALUES (
                    :tenant_id, :client_id, :quote_id, :invoice_number,
                    :total_ht, :total_tva, :total_ttc,
                    :ht_c, :tva_c, :ttc_c,
                    'issued', :items, CURRENT_DATE, CURRENT_DATE + INTERVAL '10 days'
                )
                RETURNING id
            """), {
                "tenant_id": str(tid),
                "client_id": quote["client_id"],
                "quote_id": quote_id,
                "invoice_number": inv_num,
                "total_ht": deposit_ht,
                "total_tva": deposit_tva,
                "total_ttc": deposit_ttc,
                "ht_c": int(round(deposit_ht * 100)),
                "tva_c": int(round(deposit_tva * 100)),
                "ttc_c": int(round(deposit_ttc * 100)),
                "items": json.dumps(deposit_items)
            })
            new_inv_id = inv_res.scalar()
            
            # Lier l'acompte au devis
            db.execute(text("UPDATE quotes SET deposit_invoice_id = :inv_id WHERE id = :id"), {"inv_id": new_inv_id, "id": quote_id})
            
            deposit_info = {
                "invoice_id": str(new_inv_id),
                "invoice_number": inv_num,
                "deposit_ttc": deposit_ttc
            }
        else:
            deposit_info = {
                "invoice_id": str(existing_deposit["id"]),
                "invoice_number": existing_deposit["invoice_number"]
            }

        db.commit()

        return {
            "status": "success",
            "message": "Devis signé avec succès (Bon pour Accord) !",
            "quote_id": quote_id,
            "quote_status": "signed",
            "signer_name": signer,
            "deposit_invoice": deposit_info,
            "signed_at": datetime.utcnow().isoformat()
        }
    except HTTPException as he:
        raise he
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{quote_id}/generate-deposit")
def generate_deposit_invoice(
    quote_id: str,
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    try:
        quote = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": quote_id}).mappings().first()
        if not quote:
            raise HTTPException(status_code=404, detail="Devis non trouvé")

        tid = quote.get("tenant_id") or tenant_id or DEFAULT_TENANT_ID
        total_ttc = float(quote.get("total_ttc") or (quote.get("amount_ttc_cents", 0) / 100.0))
        total_ht = float(quote.get("total_ht") or (quote.get("amount_ht_cents", 0) / 100.0))

        deposit_rate = 0.30
        deposit_ttc = round(total_ttc * deposit_rate, 2)
        deposit_ht = round(total_ht * deposit_rate, 2)
        deposit_tva = round(deposit_ttc - deposit_ht, 2)

        cnt_inv = db.execute(text("SELECT COUNT(*) as count FROM invoices WHERE tenant_id = :tenant_id"), {"tenant_id": str(tid)}).mappings().first()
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
                total_ht, total_tva, total_ttc,
                amount_ht_cents, vat_amount_cents, amount_ttc_cents,
                status, items, issue_date, due_date
            )
            VALUES (
                :tenant_id, :client_id, :quote_id, :invoice_number,
                :total_ht, :total_tva, :total_ttc,
                :ht_c, :tva_c, :ttc_c,
                'issued', :items, CURRENT_DATE, CURRENT_DATE + INTERVAL '10 days'
            )
            RETURNING id
        """), {
            "tenant_id": str(tid),
            "client_id": quote.get("client_id"),
            "quote_id": quote_id,
            "invoice_number": inv_num,
            "total_ht": deposit_ht,
            "total_tva": deposit_tva,
            "total_ttc": deposit_ttc,
            "ht_c": int(round(deposit_ht * 100)),
            "tva_c": int(round(deposit_tva * 100)),
            "ttc_c": int(round(deposit_ttc * 100)),
            "items": json.dumps(deposit_items)
        })
        invoice_id = inv_res.scalar()
        
        db.execute(text("UPDATE quotes SET deposit_invoice_id = :inv_id WHERE id = :id"), {"inv_id": invoice_id, "id": quote_id})
        db.commit()

        return {
            "invoice_id": str(invoice_id),
            "invoice_number": inv_num,
            "deposit_ht": deposit_ht,
            "deposit_tva": deposit_tva,
            "deposit_ttc": deposit_ttc,
            "status": "issued"
        }
    except HTTPException as he:
        raise he
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{quote_id}/pdf")
def download_quote_pdf(
    quote_id: str,
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    try:
        quote = db.execute(text("SELECT * FROM quotes WHERE id = :id"), {"id": quote_id}).mappings().first()
        if not quote:
            raise HTTPException(status_code=404, detail="Devis non trouvé")

        tid = quote.get("tenant_id") or tenant_id or DEFAULT_TENANT_ID
        company = db.execute(text("SELECT * FROM company_settings WHERE tenant_id = :tenant_id LIMIT 1"), {"tenant_id": str(tid)}).mappings().first()
        client = None
        if quote.get("client_id"):
            client = db.execute(text("SELECT * FROM clients WHERE id = :client_id LIMIT 1"), {"client_id": quote.get("client_id")}).mappings().first()

        generator = PDFGenerator()
        pdf_bytes = generator.generate_quote_pdf(dict(quote), dict(company) if company else {}, dict(client) if client else {})
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=Devis_{quote.get('quote_number', 'DEV')}.pdf"}
        )
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
'''

with open(quotes_py_path, "w", encoding="utf-8") as f:
    f.write(code)

print("Router quotes.py enrichi pour la signature à distance !")
