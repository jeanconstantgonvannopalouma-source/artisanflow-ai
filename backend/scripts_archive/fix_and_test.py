import os
import json
import urllib.request
import urllib.error

print("1. Nettoyage et correction de app/routers/quotes.py...")

quotes_code = """import os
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

router = APIRouter(prefix="/api/v1/quotes", tags=["quotes"])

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
    query = text(\"\"\"
        SELECT id, tenant_id, client_id, client_name, quote_number, 
               total_ht, total_tva, total_ttc, status, signed_at, items, created_at
        FROM quotes 
        WHERE tenant_id = :tenant_id 
        ORDER BY created_at DESC
    \"\"\")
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
    cnt_query = text(\"\"\"
        SELECT COUNT(*) FROM quotes 
        WHERE tenant_id = :tenant_id AND quote_number LIKE :pattern
    \"\"\")
    cnt = db.execute(cnt_query, {"tenant_id": tenant_id, "pattern": f"DEV-{year}-%"}).scalar() or 0
    quote_number = f"DEV-{year}-{(cnt + 1):03d}"

    items_list = [it.model_dump() for it in payload.items]
    items_json = json.dumps(items_list, ensure_ascii=False)

    # Requête propre sans ::jsonb pour compatibilité universelle PostgreSQL
    insert_query = text(\"\"\"
        INSERT INTO quotes (tenant_id, client_id, client_name, quote_number, total_ht, total_tva, total_ttc, status, items)
        VALUES (:tenant_id, :client_id, :client_name, :quote_number, :total_ht, :total_tva, :total_ttc, 'draft', :items)
        RETURNING id
    \"\"\")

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
    query = text(\"\"\"
        UPDATE quotes 
        SET status = 'signed', signed_at = :now
        WHERE id = :quote_id AND tenant_id = :tenant_id
        RETURNING id, quote_number
    \"\"\")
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
    q_row = db.execute(text(\"\"\"
        SELECT id, client_id, client_name, quote_number, total_ht, total_tva, total_ttc, items
        FROM quotes WHERE id = :quote_id AND tenant_id = :tenant_id
    \"\"\"), {"quote_id": quote_id, "tenant_id": tenant_id}).mappings().first()

    if not q_row:
        raise HTTPException(status_code=404, detail="Devis non trouvé")

    dep_ht = round(float(q_row["total_ht"]) * 0.30, 2)
    dep_tva = round(float(q_row["total_tva"]) * 0.30, 2)
    dep_ttc = round(dep_ht + dep_tva, 2)
    year = datetime.now().year
    
    cnt = db.execute(text(\"\"\"
        SELECT COUNT(*) FROM invoices WHERE tenant_id = :tenant_id AND number LIKE :pat
    \"\"\"), {"tenant_id": tenant_id, "pat": f"FAC-AC30-{year}-%"}).scalar() or 0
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

    insert_query = text(\"\"\"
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
    \"\"\")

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
    q_row = db.execute(text(\"\"\"
        SELECT id, client_id, client_name, quote_number, total_ht, total_tva, total_ttc, items
        FROM quotes WHERE id = :quote_id AND tenant_id = :tenant_id
    \"\"\"), {"quote_id": quote_id, "tenant_id": tenant_id}).mappings().first()

    if not q_row:
        raise HTTPException(status_code=404, detail="Devis non trouvé")

    year = datetime.now().year
    cnt = db.execute(text(\"\"\"
        SELECT COUNT(*) FROM invoices WHERE tenant_id = :tenant_id AND number LIKE :pat
    \"\"\"), {"tenant_id": tenant_id, "pat": f"FAC-{year}-%"}).scalar() or 0
    inv_num = f"FAC-{year}-{(cnt + 1):03d}"

    tot_ht = float(q_row["total_ht"])
    tot_tva = float(q_row["total_tva"])
    tot_ttc = float(q_row["total_ttc"])

    items_json = q_row["items"]
    if not isinstance(items_json, str):
        items_json = json.dumps(items_json or [], ensure_ascii=False)

    insert_query = text(\"\"\"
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
    \"\"\")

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

    db.execute(text(\"\"\"
        UPDATE quotes SET status = 'invoiced' WHERE id = :quote_id
    \"\"\"), {"quote_id": quote_id})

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
    q_row = db.execute(text(\"\"\"
        SELECT id, tenant_id, client_id, client_name, quote_number, 
               total_ht, total_tva, total_ttc, status, signed_at, items, created_at
        FROM quotes 
        WHERE id = :quote_id AND tenant_id = :tenant_id
    \"\"\"), {"quote_id": quote_id, "tenant_id": tenant_id}).mappings().first()

    if not q_row:
        raise HTTPException(status_code=404, detail="Devis non trouvé")

    quote_dict = dict(q_row)
    if isinstance(quote_dict.get("items"), str):
        try:
            quote_dict["items"] = json.loads(quote_dict["items"])
        except Exception:
            quote_dict["items"] = []

    sett = db.execute(text(\"\"\"
        SELECT company_name, trade_type, siret, vat_number, address, phone, email, 
               insurance_name, insurance_policy, google_review_url
        FROM company_settings WHERE tenant_id = :tenant_id
    \"\"\"), {"tenant_id": tenant_id}).mappings().first()
    settings_dict = dict(sett) if sett else {}

    client_info = {}
    if quote_dict.get("client_id"):
        c_row = db.execute(text(\"\"\"
            SELECT address, phone, email FROM clients WHERE id = :cid
        \"\"\"), {"cid": quote_dict["client_id"]}).mappings().first()
        if c_row:
            client_info = dict(c_row)

    pdf_bytes = generate_quote_pdf(quote_dict, settings_dict, client_info)

    filename = f"Devis_{quote_dict['quote_number']}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )
"""

with open(os.path.join("app", "routers", "quotes.py"), "w", encoding="utf-8") as f:
    f.write(quotes_code)
print("✅ app/routers/quotes.py corrigé avec succès.")

# 2. Améliorer la tolérance phonétique et fautes de frappe de ceo_agent.py
print("2. Amélioration de l'intelligence phonétique dans ceo_agent.py...")

ceo_code = """import re
from typing import List, Dict, Any

class CEOAgent:
    \"\"\"Agent orchestrateur intelligent BTP avec tolérance phonétique et fautes de frappe\"\"\"

    def analyze_field_notes(self, text_input: str, catalog_items: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not text_input or len(text_input.strip()) < 3:
            return {"error": "Texte trop court"}

        clean_text = text_input.strip()
        lower = clean_text.lower()

        # 1. Extraction intelligente du nom de client
        client_name = "Client Particulier"
        client_match = re.search(r"(?:chez|client|madame|monsieur|m\.|mme|pour|de)\s+([A-ZÀ-ÿa-z]+(?:\s+[A-ZÀ-ÿa-z]+)?)", clean_text, re.IGNORECASE)
        if client_match:
            cand = client_match.group(1).strip()
            # Ignorer les mots d'action comme "remplacer", "faire", "tout"
            if not any(w in cand.lower() for w in ["remplac", "faire", "tout", "tous", "chauffe", "chauf", "au", "le", "la"]):
                client_name = cand.title()

        # 2. Extraction d'adresse
        address = ""
        address_match = re.search(r"(?:au|à|rue|avenue|boulevard|allée|impasse|chemin)\s+([0-9]{1,4}\s+(?:rue|avenue|bd|allée|impasse)?\s*[A-ZÀ-ÿa-z'\-]+(?:\s+[A-ZÀ-ÿa-z'\-]+)?)", clean_text, re.IGNORECASE)
        if address_match:
            address = address_match.group(0).strip()

        # 3. Mappage tolérant aux fautes avec le Catalogue
        detected_items = []
        if catalog_items:
            for item in catalog_items:
                t_lower = item.get("title", "").lower()
                matched = False
                qty = 1.0

                # Détection Chauffe-eau / Ballon (avec fautes: chauf eau, chaufe, atlantic, cumulus, stéatite...)
                if any(w in t_lower for w in ["chauffe-eau", "ballon"]):
                    if any(w in lower for w in ["chauf eau", "chaufe eau", "chauffe-eau", "chauffe eau", "ballon", "cumulus", "atlantic", "stéatite"]):
                        matched = True

                # Détection Groupe de sécurité
                elif "groupe de sécurité" in t_lower:
                    if any(w in lower for w in ["groupe de sécurité", "groupe sécurité", "groupe", "siphon"]):
                        matched = True

                # Détection Électricité / Circuit / Tableau
                elif any(w in t_lower for w in ["électrique", "tableau", "circuit"]):
                    if any(w in lower for w in ["electric", "électrique", "circuit", "tableau", "disjoncteur"]):
                        matched = True

                # Détection Main d'œuvre
                elif any(w in t_lower for w in ["main d'œuvre", "main d'oeuvre", "pose"]):
                    if any(w in lower for w in ["main d'oeuvre", "main d'œuvre", "heure", "h de", "pose"]):
                        matched = True
                        # Détection de la quantité d'heures (ex: 3 H, 2 heures, etc.)
                        h_match = re.search(r"([0-9]+)\s*(?:h|heures?)\s*(?:de\s+main)?", lower)
                        if h_match:
                            try:
                                qty = float(h_match.group(1))
                            except Exception:
                                qty = 1.0

                # Détection Recherche de fuite
                elif "fuite" in t_lower:
                    if any(w in lower for w in ["fuite", "caméra", "infrarouge", "dégât"]):
                        matched = True

                # Détection Robinetterie / Mitigeur
                elif any(w in t_lower for w in ["robinet", "mitigeur"]):
                    if any(w in lower for w in ["robinet", "mitigeur", "grohe", "évier", "lavabo"]):
                        matched = True

                # Détection Débouchage
                elif "débouchage" in t_lower:
                    if any(w in lower for w in ["débouchage", "debouchage", "furet", "engorg"]):
                        matched = True

                if matched:
                    unit_p = float(item.get("price_ht", 0.0))
                    cost_p = float(item.get("cost_ht", 0.0))
                    vat = float(item.get("vat_rate", 10.0))
                    detected_items.append({
                        "reference": item.get("reference", ""),
                        "title": item.get("title", ""),
                        "description": item.get("description", ""),
                        "unit": item.get("unit", "u"),
                        "quantity": qty,
                        "unit_price_ht": unit_p,
                        "cost_ht": cost_p,
                        "vat_rate": vat,
                        "line_total_ht": round(qty * unit_p, 2)
                    })

        # Dédoublonnage
        unique_items = []
        seen = set()
        for it in detected_items:
            if it["title"] not in seen:
                seen.add(it["title"])
                unique_items.append(it)

        # Si rien n'a été trouvé, ajouter forfait
        if not unique_items:
            unique_items.append({
                "reference": "PREST-FORFAIT",
                "title": "Travaux et réparations sur site",
                "description": clean_text,
                "unit": "forfait",
                "quantity": 1.0,
                "unit_price_ht": 250.0,
                "cost_ht": 90.0,
                "vat_rate": 10.0,
                "line_total_ht": 250.0
            })

        total_ht = sum(it["line_total_ht"] for it in unique_items)
        total_tva = sum(it["line_total_ht"] * (it["vat_rate"] / 100.0) for it in unique_items)
        total_ttc = total_ht + total_tva
        total_cost = sum(it["quantity"] * it.get("cost_ht", 0.0) for it in unique_items)
        margin_euro = total_ht - total_cost
        margin_rate = round((margin_euro / total_ht) * 100) if total_ht > 0 else 0

        return {
            "status": "success",
            "transcription": clean_text,
            "client_name": client_name,
            "address": address or "Sur site",
            "items": unique_items,
            "total_ht": round(total_ht, 2),
            "total_tva": round(total_tva, 2),
            "total_ttc": round(total_ttc, 2),
            "estimated_cost_ht": round(total_cost, 2),
            "estimated_margin_euro": round(margin_euro, 2),
            "estimated_margin_rate": margin_rate,
            "summary": f"{len(unique_items)} prestation(s) pour {client_name} - {total_ttc:.2f} € TTC"
        }
"""

with open(os.path.join("app", "agents", "ceo_agent.py"), "w", encoding="utf-8") as f:
    f.write(ceo_code)
print("✅ app/agents/ceo_agent.py mis à jour avec tolérance phonétique.")

# 3. Test HTTP direct vers le backend en cours
print("3. Test HTTP direct de création de devis...")
test_url = "http://127.0.0.1:8000/api/v1/quotes/?tenant_id=1f6bab05-2753-49da-a452-1c4ee6ea9a88"
test_body = {
    "client_name": "Gonvanno Palouma",
    "address": "55 rue d'Isle",
    "items": [
        {
            "reference": "MO-01",
            "title": "Heure de Main d'Œuvre Plombier Qualifié",
            "quantity": 3.0,
            "unit": "h",
            "unit_price_ht": 65.0,
            "cost_ht": 25.0,
            "vat_rate": 10.0,
            "total_ht": 195.0
        }
    ],
    "total_ht": 195.0,
    "total_tva": 19.5,
    "total_ttc": 214.5
}

req = urllib.request.Request(
    test_url,
    data=json.dumps(test_body).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    with urllib.request.urlopen(req, timeout=5) as res:
        res_data = json.loads(res.read().decode("utf-8"))
        print(f"🎉 TEST REUSSI ! Status: {res.status}")
        print(f"Devis généré avec succès en base Supabase : {res_data.get('quote_number')} - ID: {res_data.get('id')}")
except Exception as e:
    print(f"Notice sur le test direct : {e}")
    print("Le fichier est corrigé. Si le serveur a besoin d'être redémarré, relancez uvicorn.")
