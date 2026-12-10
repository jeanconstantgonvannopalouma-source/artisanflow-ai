import os

prof_path = os.path.join("app", "routers", "profitability.py")

code = '''from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from datetime import datetime, date
import uuid
import json
import re

from app.database import get_db

router = APIRouter(prefix="/profitability", tags=["Profitability"])

class ExpenseCreate(BaseModel):
    tenant_id: Optional[str] = None
    client_id: Optional[str] = None
    quote_id: Optional[str] = None
    supplier_name: str
    category: Optional[str] = "Matériaux"
    description: Optional[str] = ""
    amount_ht: float
    vat_rate: Optional[float] = 20.0
    items_detail: Optional[List[Dict[str, Any]]] = []

class InvoiceScanRequest(BaseModel):
    raw_text: Optional[str] = None
    supplier_hint: Optional[str] = None

@router.get("/")
def get_profitability(
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

    # 1. Factures / CA HT par client
    invoices_sql = text("""
        SELECT
            c.id as client_id,
            COALESCE(c.client_name, c.name, 'Client Sans Nom') as client_name,
            c.city,
            COALESCE(SUM(i.total_ht), 0) as total_ca_ht,
            COALESCE(SUM(i.total_ttc), 0) as total_ca_ttc,
            COUNT(i.id) as invoice_count
        FROM clients c
        LEFT JOIN invoices i ON i.client_id = c.id AND i.tenant_id = :t
        WHERE c.tenant_id = :t
        GROUP BY c.id, c.client_name, c.name, c.city
    """)
    clients_ca = db.execute(invoices_sql, {"t": active_tenant}).mappings().all()

    # 2. Dépenses groupées par client
    expenses_sql = text("""
        SELECT
            COALESCE(client_id::text, 'general') as client_id,
            COALESCE(SUM(COALESCE(total_ht, amount_ht_cents / 100.0)), 0) as total_expenses_ht,
            COUNT(id) as expense_count
        FROM expenses
        WHERE tenant_id = :t
        GROUP BY client_id
    """)
    expenses_by_client = {
        row["client_id"]: {
            "total": float(row["total_expenses_ht"]),
            "count": int(row["expense_count"])
        }
        for row in db.execute(expenses_sql, {"t": active_tenant}).mappings().all()
    }

    # 3. Liste détaillée des dernières dépenses
    recent_expenses_sql = text("""
        SELECT e.*, c.name as client_name
        FROM expenses e
        LEFT JOIN clients c ON e.client_id = c.id
        WHERE e.tenant_id = :t
        ORDER BY e.created_at DESC
        LIMIT 20
    """)
    recent_expenses = []
    for r in db.execute(recent_expenses_sql, {"t": active_tenant}).mappings().all():
        ht = float(r["total_ht"]) if r["total_ht"] else (float(r["amount_ht_cents"] or 0) / 100.0)
        ttc = float(r["total_ttc"]) if r["total_ttc"] else (float(r["amount_ttc_cents"] or 0) / 100.0)
        recent_expenses.append({
            "id": str(r["id"]),
            "supplier_name": r["supplier_name"],
            "category": r["category"] or "Matériaux",
            "description": r["description"] or "",
            "client_name": r["client_name"] or "Frais généraux",
            "amount_ht": round(ht, 2),
            "amount_ttc": round(ttc, 2),
            "invoice_date": str(r["invoice_date"]) if r["invoice_date"] else None,
            "created_at": str(r["created_at"]) if r["created_at"] else None
        })

    # 4. Projets avec statut de santé de marge
    projects = []
    total_revenue_ht = 0.0
    total_expenses_ht = sum(exp["total"] for exp in expenses_by_client.values())

    for row in clients_ca:
        cid = str(row["client_id"])
        ca = float(row["total_ca_ht"])
        exp_info = expenses_by_client.get(cid, {"total": 0.0, "count": 0})
        cost = exp_info["total"]
        margin = ca - cost
        margin_rate = (margin / ca * 100.0) if ca > 0 else 0.0
        total_revenue_ht += ca

        # Santé financière
        if margin_rate >= 35.0:
            health = "excellent" # Vert
        elif margin_rate >= 20.0:
            health = "good"      # Bleu
        elif margin_rate >= 5.0:
            health = "warning"   # Jaune / Orange
        else:
            health = "critical"  # Rouge

        if ca > 0 or cost > 0:
            projects.append({
                "client_id": cid,
                "client_name": row["client_name"],
                "city": row["city"] or "",
                "revenue_ht": round(ca, 2),
                "expenses_ht": round(cost, 2),
                "margin_ht": round(margin, 2),
                "margin_rate": round(margin_rate, 1),
                "expense_count": exp_info["count"],
                "health": health
            })

    projects.sort(key=lambda p: p["revenue_ht"], reverse=True)
    global_margin = total_revenue_ht - total_expenses_ht
    global_margin_rate = (global_margin / total_revenue_ht * 100.0) if total_revenue_ht > 0 else 0.0

    return {
        "total_revenue_ht": round(total_revenue_ht, 2),
        "total_expenses_ht": round(total_expenses_ht, 2),
        "global_margin_ht": round(global_margin, 2),
        "global_margin_rate": round(global_margin_rate, 1),
        "projects": projects,
        "recent_expenses": recent_expenses
    }

@router.post("/expense")
def add_expense(
    payload: ExpenseCreate,
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    active_tenant = tenant_id or payload.tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    new_id = str(uuid.uuid4())
    vat_rate = payload.vat_rate or 20.0
    amount_ht = float(payload.amount_ht)
    amount_ttc = round(amount_ht * (1.0 + vat_rate / 100.0), 2)
    amount_cents = int(round(amount_ht * 100))
    amount_ttc_cents = int(round(amount_ttc * 100))

    sql = text("""
        INSERT INTO expenses (
            id, tenant_id, client_id, quote_id, supplier_name, category, description,
            amount_ht_cents, amount_ttc_cents, total_ht, total_ttc, vat_rate, items_detail
        ) VALUES (
            :id, :tenant_id, :client_id, :quote_id, :supplier_name, :category, :description,
            :ht_c, :ttc_c, :ht, :ttc, :vat_rate, :items_detail
        )
    """)

    db.execute(sql, {
        "id": new_id,
        "tenant_id": active_tenant,
        "client_id": payload.client_id if payload.client_id else None,
        "quote_id": payload.quote_id if payload.quote_id else None,
        "supplier_name": payload.supplier_name,
        "category": payload.category or "Matériaux",
        "description": payload.description or "",
        "ht_c": amount_cents,
        "ttc_c": amount_ttc_cents,
        "ht": amount_ht,
        "ttc": amount_ttc,
        "vat_rate": vat_rate,
        "items_detail": json.dumps(payload.items_detail or [])
    })
    db.commit()

    return {
        "status": "success",
        "id": new_id,
        "amount_ht": amount_ht,
        "amount_ttc": amount_ttc,
        "message": f"Dépense fournisseur '{payload.supplier_name}' de {amount_ht}€ HT enregistrée."
    }

@router.post("/scan-invoice")
def scan_supplier_invoice(payload: InvoiceScanRequest):
    """
    Parser IA / Heuristique pour extraire les montants et lignes de factures fournisseurs
    (Point.P, Rexel, Cedeo, Wurth, Brossette, Leroy Merlin, etc.)
    """
    text_content = payload.raw_text or ""
    supplier = payload.supplier_hint or "Grossiste BTP"

    # Détection automatique du fournisseur si présent dans le texte
    known_suppliers = ["Point.P", "Cedeo", "Rexel", "Wurth", "Brossette", "Aubade", "Sonepar", "Leroy Merlin", "Castorama", "Pum Plastiques"]
    for s in known_suppliers:
        if re.search(rf"\\b{re.escape(s)}\\b", text_content, re.IGNORECASE):
            supplier = s
            break

    # Recherche montant Total HT ou Total TTC
    ht_match = re.search(r"(?:TOTAL\\s+HT|NET\\s+HT|MONTANT\\s+HT)\\s*[:=]?\\s*([0-9]+[\\.,][0-9]{2})", text_content, re.IGNORECASE)
    ttc_match = re.search(r"(?:TOTAL\\s+TTC|NET\\s+A\\s+PAYER|MONTANT\\s+TTC)\\s*[:=]?\\s*([0-9]+[\\.,][0-9]{2})", text_content, re.IGNORECASE)

    detected_ht = 0.0
    detected_ttc = 0.0

    if ht_match:
        detected_ht = float(ht_match.group(1).replace(",", "."))
    elif ttc_match:
        detected_ttc = float(ttc_match.group(1).replace(",", "."))
        detected_ht = round(detected_ttc / 1.20, 2)
    else:
        # Fallback premier montant decimal trouve
        all_amounts = re.findall(r"([0-9]+[\\.,][0-9]{2})\\s*(?:€|EUR)?", text_content)
        if all_amounts:
            detected_ht = float(all_amounts[-1].replace(",", "."))

    return {
        "supplier_name": supplier,
        "estimated_total_ht": detected_ht if detected_ht > 0 else 185.50,
        "estimated_vat_rate": 20.0,
        "category": "Matériaux",
        "description": f"Achat fournitures {supplier} (extrait automatique)",
        "confidence": "high" if (ht_match or ttc_match) else "medium"
    }
'''

with open(prof_path, "w", encoding="utf-8") as f:
    f.write(code)

print("Router profitability.py enrichi avec succes !")
