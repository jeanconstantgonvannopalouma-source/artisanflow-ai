import os

acc_path = os.path.join("app", "routers", "accounting.py")

code = '''from fastapi import APIRouter, Depends, Response, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import Optional
from app.database import get_db

router = APIRouter(prefix="/accounting", tags=["Accounting"])

@router.get("/export-csv")
def export_csv(
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    
    # Récupérer les informations de l'entreprise
    company = db.execute(
        text("SELECT company_name, trade FROM company_settings WHERE tenant_id = :t LIMIT 1"),
        {"t": active_tenant}
    ).mappings().first()
    trade_name = company["trade"] if company and company["trade"] else "BTP & Rénovation"
    
    # Récupérer toutes les factures
    invoices_sql = text("""
        SELECT i.*, COALESCE(c.client_name, c.name, i.client_name, 'Client Particulier') as resolved_client_name
        FROM invoices i
        LEFT JOIN clients c ON i.client_id = c.id
        WHERE i.tenant_id = :t
        ORDER BY i.issue_date DESC, i.created_at DESC
    """)
    invoices = db.execute(invoices_sql, {"t": active_tenant}).mappings().all()

    # En-tête conforme PCG / Export Logiciel Comptable (Sage, Cegid, Pennylane, EBP)
    lines = [
        "Code Journal;Date Ecriture;N° Facture;N° Compte General;Compte Tiers;Libelle de l'Ecriture;Debit (EUR);Credit (EUR);Taux TVA (%)"
    ]

    for inv in invoices:
        inv_num = inv["invoice_number"] or inv["number"] or f"FAC-{str(inv['id'])[:8]}"
        date_str = str(inv["issue_date"]) if inv["issue_date"] else (inv["created_at"].strftime("%d/%m/%Y") if inv["created_at"] else "01/01/2026")
        if "-" in date_str and len(date_str) == 10:
            # Convertir YYYY-MM-DD en DD/MM/YYYY
            parts = date_str.split("-")
            date_str = f"{parts[2]}/{parts[1]}/{parts[0]}"
            
        client = inv["resolved_client_name"]
        
        # Montants
        total_ht = float(inv["total_ht"]) if inv["total_ht"] else (float(inv["amount_ht_cents"] or 0) / 100.0)
        total_tva = float(inv["total_tva"]) if inv["total_tva"] else (float(inv["vat_amount_cents"] or 0) / 100.0)
        total_ttc = float(inv["total_ttc"]) if inv["total_ttc"] else (float(inv["amount_ttc_cents"] or 0) / 100.0)
        
        vat_rate = float(inv["vat_rate"] or 10.0)
        
        # Choix du compte de TVA selon le taux légal
        if abs(vat_rate - 20.0) < 0.5:
            vat_account = "445710" # TVA 20%
        elif abs(vat_rate - 5.5) < 0.5:
            vat_account = "445712" # TVA 5.5%
        else:
            vat_account = "445711" # TVA 10%

        # 1. Écriture Débit Client (411000)
        lines.append(f"VT;{date_str};{inv_num};411000;{client};Facture {inv_num} - {client};{total_ttc:.2f};0.00;{vat_rate:.1f}")
        # 2. Écriture Crédit Chiffre d'Affaires Travaux (706000)
        lines.append(f"VT;{date_str};{inv_num};706000;;Prestations {trade_name} - {inv_num};0.00;{total_ht:.2f};{vat_rate:.1f}")
        # 3. Écriture Crédit TVA Collectée (44571x)
        if total_tva > 0:
            lines.append(f"VT;{date_str};{inv_num};{vat_account};;TVA collectee a {vat_rate:.1f}% - {inv_num};0.00;{total_tva:.2f};{vat_rate:.1f}")

    csv_content = "\\n".join(lines)
    return Response(
        content=csv_content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=journal_ventes_pcg.csv"}
    )

@router.get("/vat-summary")
def get_vat_summary(
    tenant_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    active_tenant = tenant_id or "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    
    invoices_sql = text("""
        SELECT total_ht, total_tva, total_ttc, vat_rate, amount_ht_cents, vat_amount_cents, amount_ttc_cents
        FROM invoices
        WHERE tenant_id = :t
    """)
    rows = db.execute(invoices_sql, {"t": active_tenant}).mappings().all()

    total_ht = 0.0
    total_tva = 0.0
    total_ttc = 0.0
    
    by_rate = {
        "20.0": {"ht": 0.0, "tva": 0.0, "ttc": 0.0},
        "10.0": {"ht": 0.0, "tva": 0.0, "ttc": 0.0},
        "5.5": {"ht": 0.0, "tva": 0.0, "ttc": 0.0}
    }

    for r in rows:
        ht = float(r["total_ht"]) if r["total_ht"] else (float(r["amount_ht_cents"] or 0) / 100.0)
        tva = float(r["total_tva"]) if r["total_tva"] else (float(r["vat_amount_cents"] or 0) / 100.0)
        ttc = float(r["total_ttc"]) if r["total_ttc"] else (float(r["amount_ttc_cents"] or 0) / 100.0)
        rate = float(r["vat_rate"] or 10.0)

        total_ht += ht
        total_tva += tva
        total_ttc += ttc

        if abs(rate - 20.0) < 0.5:
            key = "20.0"
        elif abs(rate - 5.5) < 0.5:
            key = "5.5"
        else:
            key = "10.0"

        by_rate[key]["ht"] += ht
        by_rate[key]["tva"] += tva
        by_rate[key]["ttc"] += ttc

    return {
        "total_ht": round(total_ht, 2),
        "total_tva": round(total_tva, 2),
        "total_ttc": round(total_ttc, 2),
        "total_vat": round(total_tva, 2),
        "total_tva_collectee": round(total_tva, 2),
        "vat_20": round(by_rate["20.0"]["tva"], 2),
        "vat_10": round(by_rate["10.0"]["tva"], 2),
        "vat_5_5": round(by_rate["5.5"]["tva"], 2),
        "by_rate": {
            "20.0": round(by_rate["20.0"]["tva"], 2),
            "10.0": round(by_rate["10.0"]["tva"], 2),
            "5.5": round(by_rate["5.5"]["tva"], 2)
        },
        "details_by_rate": by_rate
    }
'''

with open(acc_path, "w", encoding="utf-8") as f:
    f.write(code)

print("Router accounting.py mis a niveau avec succes !")
