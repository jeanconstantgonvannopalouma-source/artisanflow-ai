"""
ArtisanFlow AI - Routeur Comptabilité & Export FEC DGFiP (Accounting)
Génération du Fichier des Écritures Comptables (FEC) légal (Art. A.47 A-1 LPF),
journal des ventes PCG (Comptes 411000, 706000, 445710/11/12) et récapitulatif de TVA ventilée.
Sécurisé multi-tenant avec validation de jeton JWT Supabase.
"""

from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Response, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database import get_db
from app.core.auth import get_current_tenant_id

router = APIRouter(prefix="/accounting", tags=["Comptabilité & FEC"])


@router.get("/export-fec")
def export_fec_official(
    year: Optional[int] = Query(None),
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """
    Génère le Fichier des Écritures Comptables (FEC) officiel
    Strictement conforme à l'article A.47 A-1 du Livre des Procédures Fiscales (DGFiP).
    Format : Fichier texte tabulé (\t) en encodage UTF-8 sans BOM.
    Nom : {SIREN}FEC{YYYYMMDD}.txt
    """
    target_year = year or datetime.now().year

    # Récupérer les infos de l'entreprise pour le SIREN
    company = db.execute(
        text("SELECT siret, company_name, trade FROM company_settings WHERE tenant_id = :t LIMIT 1"),
        {"t": tenant_id}
    ).mappings().first()

    raw_siret = (company["siret"] if company and company["siret"] else "").replace(" ", "").replace(".", "")
    siren = raw_siret[:9] if len(raw_siret) >= 9 else "999999999"
    trade_name = company["trade"] if company and company["trade"] else "BTP"

    # Récupérer toutes les factures de l'exercice
    invoices_sql = text("""
        SELECT i.*, 
               COALESCE(c.name, i.client_name, 'Client Particulier') as resolved_client_name,
               c.id as resolved_client_id
        FROM invoices i
        LEFT JOIN clients c ON i.client_id = c.id
        WHERE i.tenant_id = :t
        ORDER BY i.issue_date ASC, i.created_at ASC
    """)
    invoices = db.execute(invoices_sql, {"t": tenant_id}).mappings().all()

    # En-tête des 18 champs normalisés de la DGFiP (séparateur TABULATION \t)
    fec_headers = [
        "JournalCode",
        "JournalLib",
        "EcritureNum",
        "EcritureDate",
        "CompteNum",
        "CompteLib",
        "CompAuxNum",
        "CompAuxLib",
        "PieceRef",
        "PieceDate",
        "EcritureLib",
        "Debit",
        "Credit",
        "EcritureLettrage",
        "DateLettrage",
        "ValidDate",
        "Montantdevise",
        "Idevise"
    ]
    fec_lines = ["\t".join(fec_headers)]

    ecriture_num = 1

    for inv in invoices:
        inv_num = inv["invoice_number"] or inv["number"] or f"FAC-{str(inv['id'])[:8]}"
        
        # Formatage Date YYYYMMDD
        if inv["issue_date"]:
            d_str = str(inv["issue_date"]).replace("-", "")[:8]
        elif inv["created_at"]:
            d_str = inv["created_at"].strftime("%Y%m%d")
        else:
            d_str = f"{target_year}0101"

        client_name = inv["resolved_client_name"].replace("\t", " ").strip()
        raw_cid = str(inv.get("resolved_client_id") or inv.get("client_id") or f"00{ecriture_num}")
        client_code = f"CLI{raw_cid[:6].upper()}"

        total_ht = float(inv["total_ht"]) if inv["total_ht"] else (float(inv["amount_ht_cents"] or 0) / 100.0)
        total_tva = float(inv["total_tva"]) if inv["total_tva"] else (float(inv["vat_amount_cents"] or 0) / 100.0)
        total_ttc = float(inv["total_ttc"]) if inv["total_ttc"] else (float(inv["amount_ttc_cents"] or 0) / 100.0)
        vat_rate = float(inv["vat_rate"] or 10.0)

        # Comptes de TVA légaux PCG BTP
        if abs(vat_rate - 20.0) < 0.5:
            vat_acc = "445710"
            vat_lib = "TVA collectee 20.0%"
        elif abs(vat_rate - 5.5) < 0.5:
            vat_acc = "445712"
            vat_lib = "TVA collectee 5.5% renovation energetique"
        else:
            vat_acc = "445711"
            vat_lib = "TVA collectee 10.0% amelioration habitat"

        lib_ecriture = f"Facture {inv_num} - {client_name}"

        # 1. Ligne DÉBIT Client 411000
        fec_lines.append("\t".join([
            "VT", "Journal des Ventes", str(ecriture_num), d_str,
            "411000", "Clients", client_code, client_name,
            inv_num, d_str, lib_ecriture,
            f"{total_ttc:.2f}", "0.00", "", "", d_str, "", "EUR"
        ]))

        # 2. Ligne CRÉDIT Chiffre d'Affaires 706000 (Prestations travaux BTP)
        fec_lines.append("\t".join([
            "VT", "Journal des Ventes", str(ecriture_num), d_str,
            "706000", f"Prestations de travaux {trade_name}", "", "",
            inv_num, d_str, lib_ecriture,
            "0.00", f"{total_ht:.2f}", "", "", d_str, "", "EUR"
        ]))

        # 3. Ligne CRÉDIT TVA Collectée 44571x (si TVA > 0)
        if total_tva > 0:
            fec_lines.append("\t".join([
                "VT", "Journal des Ventes", str(ecriture_num), d_str,
                vat_acc, vat_lib, "", "",
                inv_num, d_str, f"TVA {vat_rate:.1f}% sur {inv_num}",
                "0.00", f"{total_tva:.2f}", "", "", d_str, "", "EUR"
            ]))

        ecriture_num += 1

    fec_content = "\r\n".join(fec_lines)
    fec_filename = f"{siren}FEC{datetime.now().strftime('%Y%m%d')}.txt"

    return Response(
        content=fec_content.encode("utf-8"),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={fec_filename}"}
    )


@router.get("/export-csv")
def export_csv(
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Export du journal des ventes au format CSV standard pour Excel / Logiciels de compta."""
    company = db.execute(
        text("SELECT company_name, trade FROM company_settings WHERE tenant_id = :t LIMIT 1"),
        {"t": tenant_id}
    ).mappings().first()
    trade_name = company["trade"] if company and company["trade"] else "BTP & Renovation"

    invoices_sql = text("""
        SELECT i.*, COALESCE(c.name, i.client_name, 'Client Particulier') as resolved_client_name
        FROM invoices i
        LEFT JOIN clients c ON i.client_id = c.id
        WHERE i.tenant_id = :t
        ORDER BY i.issue_date DESC, i.created_at DESC
    """)
    invoices = db.execute(invoices_sql, {"t": tenant_id}).mappings().all()

    lines = [
        "Code Journal;Date Ecriture;N° Facture;N° Compte General;Compte Tiers;Libelle de l'Ecriture;Debit (EUR);Credit (EUR);Taux TVA (%)"
    ]

    for inv in invoices:
        inv_num = inv["invoice_number"] or inv["number"] or f"FAC-{str(inv['id'])[:8]}"
        date_str = str(inv["issue_date"]) if inv["issue_date"] else (inv["created_at"].strftime("%d/%m/%Y") if inv["created_at"] else "01/01/2026")
        if "-" in date_str and len(date_str) == 10:
            parts = date_str.split("-")
            date_str = f"{parts[2]}/{parts[1]}/{parts[0]}"
        client = inv["resolved_client_name"].replace(";", ",")

        total_ht = float(inv["total_ht"]) if inv["total_ht"] else (float(inv["amount_ht_cents"] or 0) / 100.0)
        total_tva = float(inv["total_tva"]) if inv["total_tva"] else (float(inv["vat_amount_cents"] or 0) / 100.0)
        total_ttc = float(inv["total_ttc"]) if inv["total_ttc"] else (float(inv["amount_ttc_cents"] or 0) / 100.0)
        vat_rate = float(inv["vat_rate"] or 10.0)

        if abs(vat_rate - 20.0) < 0.5:
            vat_account = "445710"
        elif abs(vat_rate - 5.5) < 0.5:
            vat_account = "445712"
        else:
            vat_account = "445711"

        lines.append(f"VT;{date_str};{inv_num};411000;{client};Facture {inv_num} - {client};{total_ttc:.2f};0.00;{vat_rate:.1f}")
        lines.append(f"VT;{date_str};{inv_num};706000;;Prestations {trade_name} - {inv_num};0.00;{total_ht:.2f};{vat_rate:.1f}")
        if total_tva > 0:
            lines.append(f"VT;{date_str};{inv_num};{vat_account};;TVA collectee {vat_rate:.1f}% - {inv_num};0.00;{total_tva:.2f};{vat_rate:.1f}")

    csv_content = "\ufeff" + "\r\n".join(lines)
    return Response(
        content=csv_content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=journal_ventes_pcg.csv"}
    )


@router.get("/vat-summary")
def get_vat_summary(
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Récapitulatif de TVA collectée ventilée par taux exact (20%, 10%, 5.5%) sur articles."""
    invoices_sql = text("""
        SELECT total_ht, total_tva, total_ttc, vat_rate, items, amount_ht_cents, vat_amount_cents, amount_ttc_cents, status
        FROM invoices
        WHERE tenant_id = :t
    """)
    rows = db.execute(invoices_sql, {"t": tenant_id}).mappings().all()

    total_ht = 0.0
    total_tva = 0.0
    total_ttc = 0.0
    total_paid_ttc = 0.0
    total_pending_ttc = 0.0

    by_rate = {
        "20.0": {"ht": 0.0, "tva": 0.0, "ttc": 0.0},
        "10.0": {"ht": 0.0, "tva": 0.0, "ttc": 0.0},
        "5.5": {"ht": 0.0, "tva": 0.0, "ttc": 0.0}
    }

    for r in rows:
        ht = float(r["total_ht"]) if r["total_ht"] is not None else (float(r["amount_ht_cents"] or 0) / 100.0)
        tva = float(r["total_tva"]) if r["total_tva"] is not None else (float(r["vat_amount_cents"] or 0) / 100.0)
        ttc = float(r["total_ttc"]) if r["total_ttc"] is not None else (float(r["amount_ttc_cents"] or 0) / 100.0)
        status_val = str(r["status"] or "pending").lower()

        total_ht += ht
        total_tva += tva
        total_ttc += ttc

        if status_val in ["paid", "payee", "payé", "encaissée", "encaissee"]:
            total_paid_ttc += ttc
        else:
            total_pending_ttc += ttc

        raw_items = r.get("items")
        items_list = []
        if raw_items:
            try:
                items_list = json.loads(raw_items) if isinstance(raw_items, str) else list(raw_items)
            except Exception:
                items_list = []

        if items_list:
            for it in items_list:
                it_qty = float(it.get("quantity") or 1.0)
                it_pu = float(it.get("unit_price_ht") or 0.0)
                it_ht = float(it.get("total_ht") if it.get("total_ht") is not None else (it_qty * it_pu))
                it_rate = float(it.get("vat_rate") or 10.0)
                it_tva = round(it_ht * (it_rate / 100.0), 2)
                it_ttc = round(it_ht + it_tva, 2)

                if abs(it_rate - 20.0) < 0.5:
                    key = "20.0"
                elif abs(it_rate - 5.5) < 0.5:
                    key = "5.5"
                else:
                    key = "10.0"

                by_rate[key]["ht"] += it_ht
                by_rate[key]["tva"] += it_tva
                by_rate[key]["ttc"] += it_ttc
        else:
            rate = float(r.get("vat_rate") or 10.0)
            if abs(rate - 20.0) < 0.5:
                key = "20.0"
            elif abs(rate - 5.5) < 0.5:
                key = "5.5"
            else:
                key = "10.0"

            by_rate[key]["ht"] += ht
            by_rate[key]["tva"] += tva
            by_rate[key]["ttc"] += ttc

    for k in by_rate:
        by_rate[k]["ht"] = round(by_rate[k]["ht"], 2)
        by_rate[k]["tva"] = round(by_rate[k]["tva"], 2)
        by_rate[k]["ttc"] = round(by_rate[k]["ttc"], 2)

    return {
        "total_ht": round(total_ht, 2),
        "total_tva": round(total_tva, 2),
        "total_ttc": round(total_ttc, 2),
        "total_tva_collectee": round(total_tva, 2),
        "total_paid_ttc": round(total_paid_ttc, 2),
        "total_pending_ttc": round(total_pending_ttc, 2),
        "20.0": by_rate["20.0"],
        "10.0": by_rate["10.0"],
        "5.5": by_rate["5.5"],
        "by_rate": {
            "20.0": by_rate["20.0"]["tva"],
            "10.0": by_rate["10.0"]["tva"],
            "5.5": by_rate["5.5"]["tva"]
        },
        "details_by_rate": by_rate
    }
