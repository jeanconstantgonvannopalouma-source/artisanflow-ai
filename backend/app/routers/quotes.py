import os
import json
import uuid
from datetime import datetime, timezone
from typing import List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.services.pdf_generator import generate_quote_pdf

router = APIRouter(prefix="/quotes", tags=["quotes"])

class QuoteItem(BaseModel):
    reference: Optional[str] = ""
    title: str
    description: Optional[str] = ""
    quantity: float = 1.0
    unit: str = "u"
    unit_price_ht: float
    cost_ht: Optional[float] = 0.0
    vat_rate: float = 10.0
    total_ht: float

class CreateQuoteRequest(BaseModel):
    client_id: Optional[str] = None
    client_name: str = "Client Particulier"
    client_phone: Optional[str] = ""
    client_email: Optional[str] = ""
    address: Optional[str] = ""
    items: List[QuoteItem] = []
    total_ht: Optional[float] = None
    total_tva: Optional[float] = None
    total_ttc: Optional[float] = None

class SignQuoteRequest(BaseModel):
    client_signature: Optional[str] = None
    signed_name: Optional[str] = None

@router.get("/")
def get_quotes(
    tenant_id: str = Query("1f6bab05-2753-49da-a452-1c4ee6ea9a88"),
    db: Session = Depends(get_db)
):
    query = text("""
        SELECT id, tenant_id, client_id, client_name, quote_number, 
               total_ht, total_tva, total_ttc, status, signed_at, items, created_at
        FROM quotes 
        WHERE tenant_id = :tenant_id 
        ORDER BY created_at DESC
    """)
    rows = db.execute(query, {"tenant_id": tenant_id}).mappings().all()
    results = []
    for r in rows:
        d = dict(r)
        d["id"] = str(d["id"])
        d["tenant_id"] = str(d["tenant_id"])
        if d.get("client_id"):
            d["client_id"] = str(d["client_id"])
        if d.get("created_at"):
            d["created_at"] = str(d["created_at"])
        if d.get("signed_at"):
            d["signed_at"] = str(d["signed_at"])
        if isinstance(d.get("items"), str):
            try:
                d["items"] = json.loads(d["items"])
            except Exception:
                d["items"] = []
        elif d.get("items") is None:
            d["items"] = []
        results.append(d)
    return results

@router.post("/")
def create_quote(
    payload: CreateQuoteRequest,
    tenant_id: str = Query("1f6bab05-2753-49da-a452-1c4ee6ea9a88"),
    db: Session = Depends(get_db)
):
    calc_ht = sum(float(it.quantity) * float(it.unit_price_ht) for it in payload.items)
    calc_tva = sum(float(it.quantity) * float(it.unit_price_ht) * (float(it.vat_rate) / 100.0) for it in payload.items)
    calc_ttc = calc_ht + calc_tva

    tot_ht = payload.total_ht if payload.total_ht is not None else round(calc_ht, 2)
    tot_tva = payload.total_tva if payload.total_tva is not None else round(calc_tva, 2)
    tot_ttc = payload.total_ttc if payload.total_ttc is not None else round(calc_ttc, 2)

    year = datetime.now().year
    cnt_query = text("""
        SELECT COUNT(*) FROM quotes 
        WHERE tenant_id = :tenant_id AND quote_number LIKE :pattern
    """)
    cnt = db.execute(cnt_query, {"tenant_id": tenant_id, "pattern": f"DEV-{year}-%"}).scalar() or 0
    quote_number = f"DEV-{year}-{(cnt + 1):03d}"

    items_list = [it.model_dump() for it in payload.items]
    items_json = json.dumps(items_list, ensure_ascii=False)

    # Requête propre sans ::jsonb pour compatibilité universelle PostgreSQL
    insert_query = text("""
        INSERT INTO quotes (tenant_id, client_id, client_name, quote_number, total_ht, total_tva, total_ttc, status, items)
        VALUES (:tenant_id, :client_id, :client_name, :quote_number, :total_ht, :total_tva, :total_ttc, 'draft', :items)
        RETURNING id
    """)

    res = db.execute(insert_query, {
        "tenant_id": tenant_id,
        "client_id": payload.client_id,
        "client_name": payload.client_name or "Client Particulier",
        "quote_number": quote_number,
        "total_ht": tot_ht,
        "total_tva": tot_tva,
        "total_ttc": tot_ttc,
        "items": items_json
    }).fetchone()

    db.commit()

    return {
        "status": "success",
        "id": str(res[0]),
        "quote_number": quote_number,
        "total_ht": tot_ht,
        "total_ttc": tot_ttc,
        "message": f"Devis {quote_number} créé avec succès !"
    }

@router.post("/{quote_id}/sign")
def sign_quote(
    quote_id: str,
    payload: SignQuoteRequest,
    tenant_id: str = Query("1f6bab05-2753-49da-a452-1c4ee6ea9a88"),
    db: Session = Depends(get_db)
):
    now = datetime.now(timezone.utc)
    query = text("""
        UPDATE quotes 
        SET status = 'signed', signed_at = :now
        WHERE id = :quote_id AND tenant_id = :tenant_id
        RETURNING id, quote_number
    """)
    res = db.execute(query, {
        "now": now,
        "quote_id": quote_id,
        "tenant_id": tenant_id
    }).fetchone()
    if not res:
        raise HTTPException(status_code=404, detail="Devis non trouvé")
    db.commit()
    return {"status": "success", "message": f"Devis {res[1]} signé électroniquement avec succès !"}

@router.post("/{quote_id}/generate-deposit")
def generate_deposit_invoice(
    quote_id: str,
    tenant_id: str = Query("1f6bab05-2753-49da-a452-1c4ee6ea9a88"),
    db: Session = Depends(get_db)
):
    q_row = db.execute(text("""
        SELECT id, client_id, client_name, quote_number, total_ht, total_tva, total_ttc, items
        FROM quotes WHERE id = :quote_id AND tenant_id = :tenant_id
    """), {"quote_id": quote_id, "tenant_id": tenant_id}).mappings().first()

    if not q_row:
        raise HTTPException(status_code=404, detail="Devis non trouvé")

    dep_ht = round(float(q_row["total_ht"]) * 0.30, 2)
    dep_tva = round(float(q_row["total_tva"]) * 0.30, 2)
    dep_ttc = round(dep_ht + dep_tva, 2)
    year = datetime.now().year
    
    cnt = db.execute(text("""
        SELECT COUNT(*) FROM invoices WHERE tenant_id = :tenant_id AND number LIKE :pat
    """), {"tenant_id": tenant_id, "pat": f"FAC-AC30-{year}-%"}).scalar() or 0
    inv_num = f"FAC-AC30-{year}-{(cnt + 1):03d}"

    deposit_items = [{
        "title": f"Facture d'acompte de 30% selon devis {q_row['quote_number']}",
        "description": "Acompte de démarrage des travaux (30%)",
        "quantity": 1,
        "unit": "forfait",
        "unit_price_ht": dep_ht,
        "vat_rate": 10.0,
        "total_ht": dep_ht
    }]

    insert_query = text("""
        INSERT INTO invoices (
            tenant_id, client_id, client_name, number, invoice_number, 
            total_ht, total_tva, total_ttc, 
            amount_ht_cents, amount_ttc_cents, vat_amount_cents, amount_due_cents, amount_paid_cents,
            vat_rate, status, items
        ) VALUES (
            :tenant_id, :client_id, :client_name, :number, :number,
            :total_ht, :total_tva, :total_ttc,
            :ht_cents, :ttc_cents, :tva_cents, :due_cents, 0,
            10.0, 'draft', :items
        ) RETURNING id
    """)

    res = db.execute(insert_query, {
        "tenant_id": tenant_id,
        "client_id": q_row["client_id"],
        "client_name": q_row["client_name"],
        "number": inv_num,
        "total_ht": dep_ht,
        "total_tva": dep_tva,
        "total_ttc": dep_ttc,
        "ht_cents": int(dep_ht * 100),
        "ttc_cents": int(dep_ttc * 100),
        "tva_cents": int(dep_tva * 100),
        "due_cents": int(dep_ttc * 100),
        "items": json.dumps(deposit_items, ensure_ascii=False)
    }).fetchone()

    db.commit()
    return {
        "status": "success",
        "invoice_id": str(res[0]),
        "invoice_number": inv_num,
        "total_ttc": dep_ttc,
        "message": f"Facture d'acompte 30% {inv_num} générée avec succès"
    }

@router.post("/{quote_id}/convert-to-invoice")
def convert_quote_to_invoice(
    quote_id: str,
    tenant_id: str = Query("1f6bab05-2753-49da-a452-1c4ee6ea9a88"),
    db: Session = Depends(get_db)
):
    q_row = db.execute(text("""
        SELECT id, client_id, client_name, quote_number, total_ht, total_tva, total_ttc, items
        FROM quotes WHERE id = :quote_id AND tenant_id = :tenant_id
    """), {"quote_id": quote_id, "tenant_id": tenant_id}).mappings().first()

    if not q_row:
        raise HTTPException(status_code=404, detail="Devis non trouvé")

    year = datetime.now().year
    cnt = db.execute(text("""
        SELECT COUNT(*) FROM invoices WHERE tenant_id = :tenant_id AND number LIKE :pat
    """), {"tenant_id": tenant_id, "pat": f"FAC-{year}-%"}).scalar() or 0
    inv_num = f"FAC-{year}-{(cnt + 1):03d}"

    tot_ht = float(q_row["total_ht"])
    tot_tva = float(q_row["total_tva"])
    tot_ttc = float(q_row["total_ttc"])

    items_json = q_row["items"]
    if not isinstance(items_json, str):
        items_json = json.dumps(items_json or [], ensure_ascii=False)

    insert_query = text("""
        INSERT INTO invoices (
            tenant_id, client_id, client_name, number, invoice_number, 
            total_ht, total_tva, total_ttc, 
            amount_ht_cents, amount_ttc_cents, vat_amount_cents, amount_due_cents, amount_paid_cents,
            vat_rate, status, items
        ) VALUES (
            :tenant_id, :client_id, :client_name, :number, :number,
            :total_ht, :total_tva, :total_ttc,
            :ht_cents, :ttc_cents, :tva_cents, :due_cents, 0,
            10.0, 'sent', :items
        ) RETURNING id
    """)

    res = db.execute(insert_query, {
        "tenant_id": tenant_id,
        "client_id": q_row["client_id"],
        "client_name": q_row["client_name"],
        "number": inv_num,
        "total_ht": tot_ht,
        "total_tva": tot_tva,
        "total_ttc": tot_ttc,
        "ht_cents": int(tot_ht * 100),
        "ttc_cents": int(tot_ttc * 100),
        "tva_cents": int(tot_tva * 100),
        "due_cents": int(tot_ttc * 100),
        "items": items_json
    }).fetchone()

    db.execute(text("""
        UPDATE quotes SET status = 'invoiced' WHERE id = :quote_id
    """), {"quote_id": quote_id})

    db.commit()
    return {
        "status": "success",
        "invoice_id": str(res[0]),
        "invoice_number": inv_num,
        "total_ttc": tot_ttc,
        "message": f"Devis converti en Facture de solde {inv_num}"
    }

@router.get("/{quote_id}/pdf")
def get_quote_pdf(
    quote_id: str,
    tenant_id: str = Query("1f6bab05-2753-49da-a452-1c4ee6ea9a88"),
    db: Session = Depends(get_db)
):
    q_row = db.execute(text("""
        SELECT id, tenant_id, client_id, client_name, quote_number, 
               total_ht, total_tva, total_ttc, status, signed_at, items, created_at
        FROM quotes 
        WHERE id = :quote_id AND tenant_id = :tenant_id
    """), {"quote_id": quote_id, "tenant_id": tenant_id}).mappings().first()

    if not q_row:
        raise HTTPException(status_code=404, detail="Devis non trouvé")

    quote_dict = dict(q_row)
    if isinstance(quote_dict.get("items"), str):
        try:
            quote_dict["items"] = json.loads(quote_dict["items"])
        except Exception:
            quote_dict["items"] = []

    sett = db.execute(text("""
        SELECT company_name, trade_type, siret, vat_number, address, phone, email, 
               insurance_name, insurance_policy, google_review_url
        FROM company_settings WHERE tenant_id = :tenant_id
    """), {"tenant_id": tenant_id}).mappings().first()
    settings_dict = dict(sett) if sett else {}

    client_info = {}
    if quote_dict.get("client_id"):
        c_row = db.execute(text("""
            SELECT address, phone, email FROM clients WHERE id = :cid
        """), {"cid": quote_dict["client_id"]}).mappings().first()
        if c_row:
            client_info = dict(c_row)

    pdf_bytes = generate_quote_pdf(quote_dict, settings_dict, client_info)

    filename = f"Devis_{quote_dict['quote_number']}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )



@router.get("/{quote_id}")
def get_single_quote(
    quote_id: str,
    db: Session = Depends(get_db)
):
    q_row = db.execute(text("""
        SELECT id, tenant_id, client_id, client_name, quote_number,
               total_ht, total_tva, total_ttc, status, signed_at, items, created_at
        FROM quotes
        WHERE id = :quote_id
    """), {"quote_id": quote_id}).mappings().first()
    
    if not q_row:
        raise HTTPException(status_code=404, detail="Devis non trouvé")
        
    d = dict(q_row)
    d["id"] = str(d["id"])
    d["tenant_id"] = str(d["tenant_id"])
    if d.get("client_id"):
        d["client_id"] = str(d["client_id"])
    if d.get("created_at"):
        d["created_at"] = str(d["created_at"])
    if isinstance(d.get("items"), str):
        try:
            d["items"] = json.loads(d["items"])
        except Exception:
            d["items"] = []
    return d
