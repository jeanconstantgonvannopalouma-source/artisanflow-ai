import os
import json
import uuid
from datetime import datetime, timezone
from typing import List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Response, Header
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.services.pdf_generator import generate_quote_pdf
from app.core.auth import get_current_tenant_id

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
    client_address: Optional[str] = ""
    items: List[QuoteItem] = []
    total_ht: Optional[float] = None
    total_tva: Optional[float] = None
    total_ttc: Optional[float] = None

class SignQuoteRequest(BaseModel):
    client_signature: Optional[str] = None
    signed_name: Optional[str] = None
    signer_name: Optional[str] = None

def _get_or_create_client(db: Session, tenant_id: str, client_name: str, address: str = "", phone: str = "", email: str = "") -> Optional[str]:
    """Trouve ou crée automatiquement le client dans la table clients."""
    clean_name = (client_name or "").strip()
    if not clean_name:
        clean_name = "Client Particulier"
    
    # 1. Recherche par nom
    existing = db.execute(
        text("SELECT id FROM clients WHERE tenant_id = :t AND (name ILIKE :n OR client_name ILIKE :n) LIMIT 1"),
        {"t": tenant_id, "n": f"%{clean_name}%"}
    ).mappings().first()
    
    if existing:
        return str(existing["id"])
    
    # 2. Création du client
    try:
        res = db.execute(text("""
            INSERT INTO clients (tenant_id, name, client_name, address, phone, email)
            VALUES (:t, :n, :n, :a, :p, :e)
            RETURNING id
        """), {
            "t": tenant_id,
            "n": clean_name,
            "a": address or "",
            "p": phone or "",
            "e": email or ""
        }).fetchone()
        db.commit()
        return str(res[0]) if res else None
    except Exception as e:
        db.rollback()
        return None

@router.get("/")
def get_quotes(
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    query = text("""
        SELECT id, tenant_id, client_id, client_name, quote_number,
               total_ht, total_tva, total_ttc, status, signed_at, signer_name, items, created_at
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

@router.get("/{quote_id}")
def get_single_quote(
    quote_id: str,
    db: Session = Depends(get_db)
):
    """
    Récupère les détails d'un devis pour affichage sur le portail de signature client eIDAS.
    Accessible par l'UUID unique du devis.
    """
    query = text("""
        SELECT id, tenant_id, client_id, client_name, quote_number,
               total_ht, total_tva, total_ttc, status, signed_at, signer_name, items, created_at
        FROM quotes
        WHERE id = :quote_id
    """)
    row = db.execute(query, {"quote_id": quote_id}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Devis non trouvé ou lien expiré")
    
    d = dict(row)
    d["id"] = str(d["id"])
    d["tenant_id"] = str(d["tenant_id"])
    if d.get("client_id"):
        d["client_id"] = str(d["client_id"])
    if d.get("created_at"):
        d["created_at"] = str(d["created_at"])
    if d.get("signed_at"):
        d["signed_at"] = str(d["signed_at"])

    # Récupération de l'adresse du client
    client_addr = ""
    if d.get("client_id"):
        c_row = db.execute(text("SELECT address FROM clients WHERE id = :cid"), {"cid": d["client_id"]}).mappings().first()
        if c_row and c_row.get("address"):
            client_addr = c_row["address"]
    d["client_address"] = client_addr or "Sur site / Adresse de chantier"

    # Normalisation des items pour le frontend
    raw_items = d.get("items")
    if isinstance(raw_items, str):
        try:
            parsed_items = json.loads(raw_items)
        except Exception:
            parsed_items = []
    elif isinstance(raw_items, list):
        parsed_items = raw_items
    else:
        parsed_items = []

    formatted_items = []
    for it in parsed_items:
        formatted_items.append({
            "id": it.get("id") or it.get("reference") or str(uuid.uuid4())[:8],
            "description": it.get("title") or it.get("description") or "Prestation BTP",
            "quantity": float(it.get("quantity") or 1.0),
            "unit_price": float(it.get("unit_price_ht") or it.get("unit_price") or 0.0),
            "vat_rate": float(it.get("vat_rate") or 10.0),
            "total": float(it.get("total_ht") or it.get("total") or 0.0)
        })
    d["items"] = formatted_items

    # Informations d'entreprise
    comp = db.execute(
        text("SELECT company_name, trade_type, siret, address, phone, email, insurance_name, insurance_policy FROM company_settings WHERE tenant_id = :t LIMIT 1"),
        {"t": d["tenant_id"]}
    ).mappings().first()
    d["company"] = dict(comp) if comp else {}
    return d

@router.post("/")
def create_quote(
    payload: CreateQuoteRequest,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    calc_ht = sum(float(it.quantity) * float(it.unit_price_ht) for it in payload.items)
    calc_tva = sum(float(it.quantity) * float(it.unit_price_ht) * (float(it.vat_rate) / 100.0) for it in payload.items)
    calc_ttc = calc_ht + calc_tva

    tot_ht = payload.total_ht if payload.total_ht is not None else round(calc_ht, 2)
    tot_tva = payload.total_tva if payload.total_tva is not None else round(calc_tva, 2)
    tot_ttc = payload.total_ttc if payload.total_ttc is not None else round(calc_ttc, 2)

    # Récupération / Création automatique du client
    client_id = payload.client_id
    if not client_id and payload.client_name:
        addr = payload.address or payload.client_address or ""
        client_id = _get_or_create_client(db, tenant_id, payload.client_name, addr, payload.client_phone or "", payload.client_email or "")

    year = datetime.now().year
    cnt_query = text("""
        SELECT COUNT(*) FROM quotes
        WHERE tenant_id = :tenant_id AND (quote_number LIKE :pattern OR number LIKE :pattern)
    """)
    cnt = db.execute(cnt_query, {"tenant_id": tenant_id, "pattern": f"DEV-{year}-%"}).scalar() or 0
    quote_number = f"DEV-{year}-{(cnt + 1):03d}"

    items_list = [it.model_dump() for it in payload.items]
    items_json = json.dumps(items_list, ensure_ascii=False)

    insert_query = text("""
        INSERT INTO quotes (tenant_id, client_id, client_name, quote_number, number, total_ht, total_tva, total_ttc, status, items)
        VALUES (:tenant_id, :client_id, :client_name, :quote_number, :quote_number, :total_ht, :total_tva, :total_ttc, 'draft', :items)
        RETURNING id
    """)
    res = db.execute(insert_query, {
        "tenant_id": tenant_id,
        "client_id": client_id,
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
    db: Session = Depends(get_db)
):
    now = datetime.now(timezone.utc)
    signer = payload.signer_name or payload.signed_name or "Client"

    query = text("""
        UPDATE quotes
        SET status = 'signed', signed_at = :now, signer_name = :signer
        WHERE id = :quote_id
        RETURNING id, tenant_id, quote_number, client_id, client_name, total_ht, total_tva, total_ttc
    """)
    res = db.execute(query, {
        "now": now,
        "signer": signer,
        "quote_id": quote_id
    }).mappings().first()

    if not res:
        raise HTTPException(status_code=404, detail="Devis non trouvé")

    tenant_id = str(res["tenant_id"])
    quote_number = res["quote_number"]
    client_name = res["client_name"] or "Client Particulier"
    client_id = res["client_id"]

    # Si client_id est absent, on crée/rapproche le client
    if not client_id:
        client_id = _get_or_create_client(db, tenant_id, client_name)
        if client_id:
            db.execute(text("UPDATE quotes SET client_id = :cid WHERE id = :qid"), {"cid": client_id, "qid": quote_id})

    # Vérification ou Création de la Facture d'acompte 30%
    existing_dep = db.execute(
        text("SELECT id, invoice_number FROM invoices WHERE quote_id = :qid AND tenant_id = :t LIMIT 1"),
        {"qid": quote_id, "t": tenant_id}
    ).mappings().first()

    deposit_invoice = None
    if existing_dep:
        deposit_invoice = {
            "id": str(existing_dep["id"]),
            "invoice_number": existing_dep["invoice_number"]
        }
    else:
        # Calcul multi-taux exact des lignes d'acompte
        deposit_items = []
        raw_items = res.get("items") or []
        items_list = json.loads(raw_items) if isinstance(raw_items, str) else list(raw_items)
        
        calc_dep_ht = 0.0
        calc_dep_tva = 0.0
        
        if items_list:
            for it in items_list:
                it_qty = float(it.get("quantity") or 1.0)
                it_pu = float(it.get("unit_price_ht") or 0.0)
                it_total_ht = float(it.get("total_ht") or (it_qty * it_pu))
                it_vat_rate = float(it.get("vat_rate") or 10.0)
                
                line_dep_ht = round(it_total_ht * 0.30, 2)
                line_dep_tva = round(line_dep_ht * (it_vat_rate / 100.0), 2)
                
                calc_dep_ht += line_dep_ht
                calc_dep_tva += line_dep_tva
                
                deposit_items.append({
                    "reference": f"AC30-{it.get('reference', 'LOT')}",
                    "title": f"Acompte 30% - {it.get('title', 'Prestation')}",
                    "description": f"Acompte de démarrage (30%) sur : {it.get('title', '')}",
                    "quantity": 1,
                    "unit": "forfait",
                    "unit_price_ht": line_dep_ht,
                    "vat_rate": it_vat_rate,
                    "total_ht": line_dep_ht
                })
            dep_ht = round(calc_dep_ht, 2)
            dep_tva = round(calc_dep_tva, 2)
            dep_ttc = round(dep_ht + dep_tva, 2)
        else:
            dep_ht = round(float(res["total_ht"]) * 0.30, 2)
            dep_tva = round(float(res["total_tva"]) * 0.30, 2)
            dep_ttc = round(dep_ht + dep_tva, 2)
            deposit_items = [{
                "reference": "AC30-GLOBAL",
                "title": f"Facture d'acompte de 30% selon devis {quote_number}",
                "description": "Acompte de démarrage des travaux (30%)",
                "quantity": 1,
                "unit": "forfait",
                "unit_price_ht": dep_ht,
                "vat_rate": 10.0,
                "total_ht": dep_ht
            }]

        year = datetime.now().year
        cnt = db.execute(text("""
            SELECT COUNT(*) FROM invoices WHERE tenant_id = :tenant_id AND (number LIKE :pat OR invoice_number LIKE :pat)
        """), {"tenant_id": tenant_id, "pat": f"FAC-AC30-{year}-%"}).scalar() or 0
        inv_num = f"FAC-AC30-{year}-{(cnt + 1):03d}"

        inv_res = db.execute(text("""
            INSERT INTO invoices (
                tenant_id, client_id, quote_id, client_name, number, invoice_number,
                issue_date, due_date,
                total_ht, total_tva, total_ttc,
                amount_ht_cents, amount_ttc_cents, vat_amount_cents, amount_due_cents, amount_paid_cents,
                vat_rate, status, items
            ) VALUES (
                :tenant_id, :client_id, :quote_id, :client_name, :number, :number,
                CURRENT_DATE, (CURRENT_DATE + INTERVAL '30 days'),
                :total_ht, :total_tva, :total_ttc,
                :ht_cents, :ttc_cents, :tva_cents, :due_cents, 0,
                10.0, 'draft', :items
            ) RETURNING id
        """), {
            "tenant_id": tenant_id,
            "client_id": client_id,
            "quote_id": quote_id,
            "client_name": client_name,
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

        deposit_invoice = {
            "id": str(inv_res[0]),
            "invoice_number": inv_num
        }

    db.commit()

    return {
        "status": "success",
        "message": f"Devis {quote_number} validé et signé électroniquement !",
        "quote_id": str(res["id"]),
        "deposit_invoice": deposit_invoice
    }

@router.post("/{quote_id}/generate-deposit")
def generate_deposit_invoice(
    quote_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    q_row = db.execute(text("""
        SELECT id, client_id, client_name, quote_number, total_ht, total_tva, total_ttc, items
        FROM quotes WHERE id = :quote_id AND tenant_id = :tenant_id
    """), {"quote_id": quote_id, "tenant_id": tenant_id}).mappings().first()

    if not q_row:
        raise HTTPException(status_code=404, detail="Devis non trouvé")

    existing = db.execute(
        text("SELECT id, invoice_number, total_ttc FROM invoices WHERE quote_id = :qid AND tenant_id = :t LIMIT 1"),
        {"qid": quote_id, "t": tenant_id}
    ).mappings().first()

    if existing:
        return {
            "status": "success",
            "invoice_id": str(existing["id"]),
            "invoice_number": existing["invoice_number"],
            "total_ttc": float(existing["total_ttc"]),
            "message": f"Facture d'acompte {existing['invoice_number']} déjà existante."
        }

    client_id = q_row["client_id"] or _get_or_create_client(db, tenant_id, q_row["client_name"])

    raw_items = q_row.get("items") or []
    items_list = json.loads(raw_items) if isinstance(raw_items, str) else list(raw_items)
    deposit_items = []
    calc_dep_ht = 0.0
    calc_dep_tva = 0.0

    if items_list:
        for it in items_list:
            it_qty = float(it.get("quantity") or 1.0)
            it_pu = float(it.get("unit_price_ht") or 0.0)
            it_total_ht = float(it.get("total_ht") or (it_qty * it_pu))
            it_vat_rate = float(it.get("vat_rate") or 10.0)
            
            line_dep_ht = round(it_total_ht * 0.30, 2)
            line_dep_tva = round(line_dep_ht * (it_vat_rate / 100.0), 2)
            
            calc_dep_ht += line_dep_ht
            calc_dep_tva += line_dep_tva
            
            deposit_items.append({
                "reference": f"AC30-{it.get('reference', 'LOT')}",
                "title": f"Acompte 30% - {it.get('title', 'Prestation')}",
                "description": f"Acompte de démarrage (30%) sur : {it.get('title', '')}",
                "quantity": 1,
                "unit": "forfait",
                "unit_price_ht": line_dep_ht,
                "vat_rate": it_vat_rate,
                "total_ht": line_dep_ht
            })
        dep_ht = round(calc_dep_ht, 2)
        dep_tva = round(calc_dep_tva, 2)
        dep_ttc = round(dep_ht + dep_tva, 2)
    else:
        dep_ht = round(float(q_row["total_ht"]) * 0.30, 2)
        dep_tva = round(float(q_row["total_tva"]) * 0.30, 2)
        dep_ttc = round(dep_ht + dep_tva, 2)
        deposit_items = [{
            "reference": "AC30-GLOBAL",
            "title": f"Facture d'acompte de 30% selon devis {q_row['quote_number']}",
            "description": "Acompte de démarrage des travaux (30%)",
            "quantity": 1,
            "unit": "forfait",
            "unit_price_ht": dep_ht,
            "vat_rate": 10.0,
            "total_ht": dep_ht
        }]

    year = datetime.now().year
    cnt = db.execute(text("""
        SELECT COUNT(*) FROM invoices WHERE tenant_id = :tenant_id AND (number LIKE :pat OR invoice_number LIKE :pat)
    """), {"tenant_id": tenant_id, "pat": f"FAC-AC30-{year}-%"}).scalar() or 0
    inv_num = f"FAC-AC30-{year}-{(cnt + 1):03d}"

    insert_query = text("""
        INSERT INTO invoices (
            tenant_id, client_id, quote_id, client_name, number, invoice_number,
            issue_date, due_date,
            total_ht, total_tva, total_ttc,
            amount_ht_cents, amount_ttc_cents, vat_amount_cents, amount_due_cents, amount_paid_cents,
            vat_rate, status, items
        ) VALUES (
            :tenant_id, :client_id, :quote_id, :client_name, :number, :number,
            CURRENT_DATE, (CURRENT_DATE + INTERVAL '30 days'),
            :total_ht, :total_tva, :total_ttc,
            :ht_cents, :ttc_cents, :tva_cents, :due_cents, 0,
            10.0, 'draft', :items
        ) RETURNING id
    """)

    res = db.execute(insert_query, {
        "tenant_id": tenant_id,
        "client_id": client_id,
        "quote_id": quote_id,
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
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    q_row = db.execute(text("""
        SELECT id, client_id, client_name, quote_number, total_ht, total_tva, total_ttc, items
        FROM quotes WHERE id = :quote_id AND tenant_id = :tenant_id
    """), {"quote_id": quote_id, "tenant_id": tenant_id}).mappings().first()

    if not q_row:
        raise HTTPException(status_code=404, detail="Devis non trouvé")

    client_id = q_row["client_id"] or _get_or_create_client(db, tenant_id, q_row["client_name"])

    # Vérification si un acompte de 30% existe pour le déduire
    deposit_inv = db.execute(
        text("SELECT * FROM invoices WHERE quote_id = :qid AND tenant_id = :t LIMIT 1"),
        {"qid": quote_id, "t": tenant_id}
    ).mappings().first()

    total_market_ht = float(q_row["total_ht"])
    total_market_tva = float(q_row["total_tva"])
    total_market_ttc = float(q_row["total_ttc"])

    raw_items = q_row["items"]
    items_list = json.loads(raw_items) if isinstance(raw_items, str) else list(raw_items or [])

    if deposit_inv:
        dep_ht = float(deposit_inv.get("total_ht") or 0.0)
        dep_num = deposit_inv.get("invoice_number") or deposit_inv.get("number") or "Acompte 30%"
        items_list.append({
            "reference": "DED-ACOMPTE-30",
            "title": f"Déduction acompte 30% perçu ({dep_num})",
            "description": f"Règlement acompte à la commande sur devis {q_row['quote_number']}",
            "quantity": 1,
            "unit": "forfait",
            "unit_price_ht": -dep_ht,
            "vat_rate": 10.0,
            "total_ht": -dep_ht
        })
        final_ht = round(total_market_ht - dep_ht, 2)
        final_tva = round(total_market_tva - float(deposit_inv.get("total_tva") or 0.0), 2)
        final_ttc = round(final_ht + final_tva, 2)
    else:
        final_ht = total_market_ht
        final_tva = total_market_tva
        final_ttc = total_market_ttc

    year = datetime.now().year
    cnt = db.execute(text("""
        SELECT COUNT(*) FROM invoices WHERE tenant_id = :tenant_id AND number LIKE :pat
    """), {"tenant_id": tenant_id, "pat": f"FAC-{year}-%"}).scalar() or 0
    inv_num = f"FAC-{year}-{(cnt + 1):03d}"

    insert_query = text("""
        INSERT INTO invoices (
            tenant_id, client_id, quote_id, client_name, number, invoice_number,
            issue_date, due_date,
            total_ht, total_tva, total_ttc,
            amount_ht_cents, amount_ttc_cents, vat_amount_cents, amount_due_cents, amount_paid_cents,
            vat_rate, status, items
        ) VALUES (
            :tenant_id, :client_id, :quote_id, :client_name, :number, :number,
            CURRENT_DATE, (CURRENT_DATE + INTERVAL '30 days'),
            :total_ht, :total_tva, :total_ttc,
            :ht_cents, :ttc_cents, :tva_cents, :due_cents, 0,
            10.0, 'sent', :items
        ) RETURNING id
    """)

    res = db.execute(insert_query, {
        "tenant_id": tenant_id,
        "client_id": client_id,
        "quote_id": quote_id,
        "client_name": q_row["client_name"],
        "number": inv_num,
        "total_ht": final_ht,
        "total_tva": final_tva,
        "total_ttc": final_ttc,
        "ht_cents": int(final_ht * 100),
        "ttc_cents": int(final_ttc * 100),
        "tva_cents": int(final_tva * 100),
        "due_cents": int(final_ttc * 100),
        "items": json.dumps(items_list, ensure_ascii=False)
    }).fetchone()

    db.execute(text("""
        UPDATE quotes SET status = 'invoiced' WHERE id = :quote_id
    """), {"quote_id": quote_id})
    db.commit()

    return {
        "status": "success",
        "invoice_id": str(res[0]),
        "invoice_number": inv_num,
        "total_ttc": final_ttc,
        "message": f"Devis {q_row['quote_number']} converti en Facture de solde {inv_num}"
    }

@router.get("/{quote_id}/pdf")
def get_quote_pdf(
    quote_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    q_row = db.execute(text("""
        SELECT id, tenant_id, client_id, client_name, quote_number,
               total_ht, total_tva, total_ttc, status, signed_at, signer_name, items, created_at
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
               insurance_name, insurance_policy, google_review_url, iban, bic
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
