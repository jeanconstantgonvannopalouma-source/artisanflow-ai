"""
ArtisanFlow AI - Routeur Emails & Envois Certifiés
Envoi de devis avec signature en ligne, reçus de paiement d'acompte (30%)
et Pack Clôture complet (Facture solde 70% + PV Réception Spinetta + Cerfa 13948*05).
Sécurisé multi-tenant avec validation de jeton JWT Supabase.
"""

import os
import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database import get_db
from app.core.auth import get_current_tenant_id
from app.services.email_service import build_email_template, send_email_with_attachments
from app.services.pdf_generator import (
    generate_quote_pdf,
    generate_invoice_pdf,
    generate_intervention_pdf,
    generate_cerfa_vat_pdf
)

router = APIRouter(prefix="/emails", tags=["Emails"])

FRONTEND_URL = os.getenv("FRONTEND_URL") or os.getenv("APP_URL") or "http://localhost:3000"


def parse_json_items(raw_items):
    if not raw_items:
        return []
    if isinstance(raw_items, str):
        try:
            return json.loads(raw_items)
        except Exception:
            return []
    return raw_items if isinstance(raw_items, list) else []


@router.post("/send-quote/{quote_id}")
def send_quote_email(
    quote_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """
    Envoie le devis PDF au client avec le lien de signature électronique directe.
    Accès strictement réservé au tenant propriétaire du devis.
    """
    q_sql = text("""
        SELECT q.*,
               c.name as client_name, c.email as client_email, c.address as client_address
        FROM quotes q
        LEFT JOIN clients c ON q.client_id = c.id
        WHERE q.id = :id AND q.tenant_id = :tenant_id
    """)
    quote = db.execute(q_sql, {"id": quote_id, "tenant_id": tenant_id}).mappings().first()
    if not quote:
        raise HTTPException(status_code=404, detail="Devis introuvable ou accès non autorisé.")

    client_email = quote.get("client_email") or "client@artisanflow.fr"
    client_name = quote.get("client_name") or quote.get("client_name_cached") or "Madame, Monsieur"

    comp = db.execute(
        text("SELECT * FROM company_settings WHERE tenant_id = :t LIMIT 1"),
        {"t": tenant_id}
    ).mappings().first() or {}

    client_dict = {
        "name": client_name,
        "email": client_email,
        "address": quote.get("client_address") or ""
    }

    quote_dict = dict(quote)
    quote_dict["items"] = parse_json_items(quote.get("items"))
    quote_dict["client_name"] = client_name

    total_ttc = float(quote.get("total_ttc") or 0)
    total_ht = float(quote.get("total_ht") or (total_ttc / 1.10))

    pdf_bytes = generate_quote_pdf(quote_dict, dict(comp), client_dict)

    sign_url = f"{FRONTEND_URL}/sign/{quote['id']}"

    html = build_email_template(
        title=f"Votre devis de travaux #{quote.get('quote_number') or quote.get('number')}",
        recipient_name=client_name,
        main_message="Veuillez trouver ci-joint votre devis détaillé. Vous pouvez le consulter et le valider par signature électronique certifiée en cliquant sur le bouton ci-dessous :",
        action_button_text="Examiner et Signer le Devis",
        action_button_url=sign_url,
        details={
            "Devis N°": str(quote.get("quote_number") or quote.get("number") or "DEV-001"),
            "Montant Total HT": f"{total_ht:.2f} €",
            "Montant Total TTC": f"{total_ttc:.2f} €",
            "Acompte de démarrage (30%)": f"{(total_ttc * 0.3):.2f} €",
        },
        company_name=comp.get("company_name", "ArtisanFlow BTP")
    )

    quote_num = quote.get("quote_number") or quote.get("number") or "DEVIS"
    return send_email_with_attachments(
        to_email=client_email,
        subject=f"Devis #{quote_num} - {comp.get('company_name', 'ArtisanFlow')}",
        html_content=html,
        attachments=[{"filename": f"Devis_{quote_num}.pdf", "content": pdf_bytes}]
    )


@router.post("/send-deposit-receipt/{invoice_id}")
def send_deposit_receipt_email(
    invoice_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """
    Envoie le reçu de règlement de l'acompte 30% avec la facture acquittée en pièce jointe.
    """
    inv_sql = text("""
        SELECT i.*, c.name as client_name, c.email as client_email, c.address as client_address
        FROM invoices i
        LEFT JOIN clients c ON i.client_id = c.id
        WHERE i.id = :id AND i.tenant_id = :tenant_id
    """)
    inv = db.execute(inv_sql, {"id": invoice_id, "tenant_id": tenant_id}).mappings().first()
    if not inv:
        raise HTTPException(status_code=404, detail="Facture introuvable ou accès non autorisé.")

    client_email = inv.get("client_email") or "client@artisanflow.fr"
    client_name = inv.get("client_name") or "Madame, Monsieur"

    comp = db.execute(
        text("SELECT * FROM company_settings WHERE tenant_id = :t LIMIT 1"),
        {"t": tenant_id}
    ).mappings().first() or {}

    client_dict = {
        "name": client_name,
        "email": client_email,
        "address": inv.get("client_address") or ""
    }

    inv_dict = dict(inv)
    inv_dict["items"] = parse_json_items(inv.get("items"))
    inv_dict["client_name"] = client_name

    pdf_bytes = generate_invoice_pdf(inv_dict, dict(comp), client_dict)

    total_ttc = float(inv.get("total_ttc") or 0)
    inv_num = inv.get("invoice_number") or inv.get("number") or "FAC"

    html = build_email_template(
        title="Confirmation de paiement - Acompte de démarrage",
        recipient_name=client_name,
        main_message="Nous vous confirmons la bonne réception du règlement de votre acompte de 30%. Votre facture d'acompte acquittée est disponible en pièce jointe.",
        details={
            "Facture d'Acompte N°": inv_num,
            "Montant Réglé": f"{total_ttc:.2f} € TTC",
            "Statut": "ACQUITTÉ (Carte Bancaire)",
        },
        company_name=comp.get("company_name", "ArtisanFlow BTP")
    )

    return send_email_with_attachments(
        to_email=client_email,
        subject=f"Reçu de paiement - Facture {inv_num}",
        html_content=html,
        attachments=[{"filename": f"Facture_{inv_num}.pdf", "content": pdf_bytes}]
    )


@router.post("/send-closing-pack/{quote_id}")
def send_closing_pack_email(
    quote_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """
    Envoie le Pack Clôture complet au client :
    1. Facture de solde 70% (avec acompte déduit)
    2. PV de Réception de Chantier (Garantie Spinetta)
    3. CERFA 13948*05 (Attestation TVA BTP)
    """
    q = db.execute(
        text("SELECT * FROM quotes WHERE id = :id AND tenant_id = :tenant_id"),
        {"id": quote_id, "tenant_id": tenant_id}
    ).mappings().first()
    if not q:
        raise HTTPException(status_code=404, detail="Devis introuvable ou accès non autorisé.")

    client = None
    if q.get("client_id"):
        client = db.execute(
            text("SELECT * FROM clients WHERE id = :id AND tenant_id = :tenant_id"),
            {"id": q["client_id"], "tenant_id": tenant_id}
        ).mappings().first()
    client_dict = {
        "name": (client.get("name") if client else None) or "Client",
        "email": (client.get("email") if client else None) or "client@artisanflow.fr",
        "address": (client.get("address") if client else None) or "Adresse du chantier"
    }

    comp = db.execute(
        text("SELECT * FROM company_settings WHERE tenant_id = :t LIMIT 1"),
        {"t": tenant_id}
    ).mappings().first() or {}

    inv = db.execute(
        text("SELECT * FROM invoices WHERE quote_id = :qid AND tenant_id = :tenant_id AND invoice_number NOT LIKE 'FAC-AC30-%' ORDER BY created_at DESC LIMIT 1"),
        {"qid": quote_id, "tenant_id": tenant_id}
    ).mappings().first()

    attachments = []
    quote_num = q.get("quote_number") or q.get("number") or "DEVIS"

    # 1. Facture de solde
    if inv:
        inv_dict = dict(inv)
        inv_dict["items"] = parse_json_items(inv.get("items"))
        inv_dict["client_name"] = client_dict["name"]
        pdf_inv = generate_invoice_pdf(inv_dict, dict(comp), client_dict)
        inv_num = inv.get("invoice_number") or inv.get("number") or "SOLDE"
        attachments.append({"filename": f"Facture_Solde_{inv_num}.pdf", "content": pdf_inv})

    # 2. PV Réception
    intervention_data = {
        "title": f"Réception Chantier - Devis #{quote_num}",
        "description": "Travaux achevés et réceptionnés conformément au devis et aux règles de l'art.",
        "status": "completed",
        "quote_number": quote_num,
        "client_name": client_dict["name"],
        "address": client_dict["address"]
    }
    pdf_pv = generate_intervention_pdf(intervention_data, dict(comp), client_dict)
    attachments.append({"filename": f"PV_Reception_{quote_num}.pdf", "content": pdf_pv})

    # 3. CERFA TVA
    cerfa_data = dict(inv) if inv else dict(q)
    cerfa_data["items"] = parse_json_items(cerfa_data.get("items"))
    pdf_cerfa = generate_cerfa_vat_pdf(cerfa_data, dict(comp), client_dict)
    attachments.append({"filename": f"CERFA_13948_05_{quote_num}.pdf", "content": pdf_cerfa})

    html = build_email_template(
        title="Livraison & Clôture de Chantier - Documents Officiels",
        recipient_name=client_dict["name"],
        main_message="Les travaux sur votre chantier sont désormais achevés. Vous trouverez en pièces jointes votre dossier officiel complet : Facture de solde, Procès-Verbal de Réception (garantie décennale activée) et attestation CERFA simplifiée.",
        details={
            "Chantier": f"Devis #{quote_num}",
            "Réf Solde": (inv.get("invoice_number") if inv else "En cours"),
            "Statut": "Travaux Réceptionnés",
            "Garantie": "Décennale Spinetta Activée"
        },
        company_name=comp.get("company_name", "ArtisanFlow BTP")
    )

    return send_email_with_attachments(
        to_email=client_dict["email"],
        subject=f"Dossier de Clôture Chantier - Devis #{quote_num}",
        html_content=html,
        attachments=attachments
    )