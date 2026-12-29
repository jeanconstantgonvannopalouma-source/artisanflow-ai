import csv
import io
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session
from pydantic import UUID4
from app.core.database import get_db
from app.models import Invoice, Client

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/export-csv", summary="Export du Journal des Ventes (Format Comptable Français)")
def export_sales_journal_csv(
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """Génère le fichier CSV du journal des ventes conforme aux normes comptables françaises."""
    invoices = db.query(Invoice).filter(Invoice.tenant_id == tenant_id).order_by(Invoice.issue_date.asc()).all()

    output = io.StringIO()
    # Utilisation du point-virgule (standard Excel français)
    writer = csv.writer(output, delimiter=';')

    # En-tête des colonnes comptables standard (Plan Comptable Général)
    writer.writerow([
        "Code Journal",
        "Date Écriture",
        "N° Facture",
        "N° Compte Général",
        "Compte Tiers (Client)",
        "Libellé de l'Écriture",
        "Débit (€)",
        "Crédit (€)",
        "Taux TVA (%)"
    ])

    for inv in invoices:
        client = db.query(Client).filter(Client.id == inv.client_id).first()
        client_name = client.company_name or f"{client.first_name or ''} {client.last_name or ''}".strip() if client else "Client Inconnu"
        date_str = inv.issue_date.strftime("%d/%m/%Y") if inv.issue_date else datetime.now().strftime("%d/%m/%Y")

        ht = inv.amount_ht_cents / 100.0
        tva = inv.vat_amount_cents / 100.0
        ttc = inv.amount_ttc_cents / 100.0
        rate = float(inv.vat_rate)

        # 1. Ligne Débit : Compte Client (411000) pour le montant TTC
        writer.writerow([
            "VT",
            date_str,
            inv.invoice_number,
            "411000",
            client_name[:20],
            f"Facture {inv.invoice_number} - {client_name}",
            f"{ttc:.2f}".replace('.', ','),
            "0,00",
            ""
        ])

        # 2. Ligne Crédit : Compte Prestations / Travaux (706000) pour le montant HT
        writer.writerow([
            "VT",
            date_str,
            inv.invoice_number,
            "706000",
            "",
            f"Prestations travaux plomberie {inv.invoice_number}",
            "0,00",
            f"{ht:.2f}".replace('.', ','),
            f"{rate:.1f}".replace('.', ',')
        ])

        # 3. Ligne Crédit : Compte TVA Collectée (445710) pour le montant TVA
        if tva > 0:
            writer.writerow([
                "VT",
                date_str,
                inv.invoice_number,
                "445710",
                "",
                f"TVA collectée {rate:.1f}% sur {inv.invoice_number}",
                "0,00",
                f"{tva:.2f}".replace('.', ','),
                f"{rate:.1f}".replace('.', ',')
            ])

    filename = f"Journal_Ventes_{datetime.now().strftime('%Y_%m')}.csv"
    csv_bytes = output.getvalue().encode("utf-8-sig") # BOM UTF-8 pour ouverture parfaite dans Microsoft Excel

    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/vat-summary", summary="Récapitulatif de TVA collectée par taux")
def get_vat_summary(tenant_id: UUID4 = Query(...), db: Session = Depends(get_db)):
    """Calcule la ventilation de la TVA collectée pour la déclaration de TVA CA3 / CA12."""
    invoices = db.query(Invoice).filter(Invoice.tenant_id == tenant_id).all()

    summary = {
        "20.0": {"ht": 0.0, "tva": 0.0, "ttc": 0.0},
        "10.0": {"ht": 0.0, "tva": 0.0, "ttc": 0.0},
        "5.5": {"ht": 0.0, "tva": 0.0, "ttc": 0.0},
        "total_tva_collectee": 0.0
    }

    for inv in invoices:
        rate_str = f"{float(inv.vat_rate):.1f}" if float(inv.vat_rate) in [10.0, 5.5] else "20.0"
        if rate_str not in summary:
            summary[rate_str] = {"ht": 0.0, "tva": 0.0, "ttc": 0.0}

        ht = inv.amount_ht_cents / 100.0
        tva = inv.vat_amount_cents / 100.0
        ttc = inv.amount_ttc_cents / 100.0

        summary[rate_str]["ht"] += ht
        summary[rate_str]["tva"] += tva
        summary[rate_str]["ttc"] += ttc
        summary["total_tva_collectee"] += tva

    return summary
