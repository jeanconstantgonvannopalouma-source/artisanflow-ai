"""
ArtisanFlow AI - Routeur Relances & Contentieux (Reminders)
Gestion automatisée des relances d'impayés et calcul des pénalités légales
selon l'Article L.441-10 et D.441-5 du Code de commerce (taux légal x3 + 40 €).
Génération de Mise en Demeure sous huitaine et envoi d'emails certifiés.
Sécurisé multi-tenant avec validation de jeton JWT Supabase.
"""

import io
import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.database import get_db
from app.core.auth import get_current_tenant_id
from app.services.email_service import build_email_template, send_email_with_attachments
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

router = APIRouter(prefix="/reminders", tags=["Relances & Impayés"])

# Taux légal x3 (Article L.441-10 C.Com) : env. 15.21% annuel
ANNUAL_PENALTY_RATE = 0.1521
FIXED_RECOVERY_INDEMNITY = 40.00


def calculate_overdue_penalties(total_ttc: float, days_overdue: int):
    """
    Calcule les pénalités de retard légales BTP :
    - Intérêts journaliers au taux légal x3
    - Indemnité forfaitaire de 40 €
    """
    if days_overdue <= 0:
        return {
            "days_overdue": 0,
            "interest_amount": 0.0,
            "fixed_indemnity": 0.0,
            "total_due_with_penalties": total_ttc,
            "level": 0
        }

    # Intérêts prorata temporis journalier
    daily_rate = ANNUAL_PENALTY_RATE / 365.0
    interest = round(total_ttc * daily_rate * days_overdue, 2)
    fixed = FIXED_RECOVERY_INDEMNITY
    total = round(total_ttc + interest + fixed, 2)

    level = 1
    if days_overdue >= 30:
        level = 3
    elif days_overdue >= 15:
        level = 2

    return {
        "days_overdue": days_overdue,
        "interest_amount": interest,
        "fixed_indemnity": fixed,
        "total_due_with_penalties": total,
        "level": level
    }


def generate_formal_notice_pdf(invoice_data: dict, company_data: dict, client_data: dict) -> bytes:
    """
    Génère la Lettre Officielle de Mise en Demeure de Payer (Art. L.441-10 C.Com & Art. 1344 C.Civ).
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "FormalTitle",
        parent=styles["Heading1"],
        fontSize=16,
        leading=20,
        textColor=colors.HexColor("#991b1b"),  # Rouge sombre légal
        alignment=1,  # Centré
        fontName="Helvetica-Bold"
    )
    bold_style = ParagraphStyle("Bold", parent=styles["Normal"], fontSize=10, leading=14, fontName="Helvetica-Bold")
    normal_style = ParagraphStyle("NormalText", parent=styles["Normal"], fontSize=9.5, leading=14, textColor=colors.HexColor("#1e293b"))

    story = []

    # En-tête Expéditeur / Destinataire
    comp_p = Paragraph(f"""
        <b>{company_data.get('company_name', 'ArtisanFlow BTP')}</b><br/>
        {company_data.get('address', 'Adresse entreprise')}<br/>
        SIRET : {company_data.get('siret', 'Non renseigné')}<br/>
        Tél : {company_data.get('phone', 'Non renseigné')}
    """, normal_style)

    client_p = Paragraph(f"""
        <b>DESTINATAIRE :</b><br/>
        <b>{client_data.get('name', 'Client')}</b><br/>
        {client_data.get('address', 'Adresse du client')}<br/>
        Email : {client_data.get('email', 'Non renseigné')}
    """, normal_style)

    header_table = Table([[comp_p, client_p]], colWidths=[260, 250])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (1,0), (1,0), 20),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 20))

    today_str = datetime.date.today().strftime("%d/%m/%Y")
    story.append(Paragraph(f"<b>Fait le :</b> {today_str} — <b>Lettre recommandée avec accusé de réception</b>", normal_style))
    story.append(Spacer(1, 15))

    story.append(Paragraph("OBJET : MISE EN DEMEURE DE PAYER SOUS HUITAINE", title_style))
    story.append(Paragraph("RÉFÉRENCE LÉGALE : Article L.441-10 du Code de commerce & Article 1344 du Code civil", ParagraphStyle("Sub", alignment=1, fontSize=8.5, textColor=colors.HexColor("#64748b"))))
    story.append(Spacer(1, 15))

    inv_num = invoice_data.get("invoice_number", "FAC-001")
    total_ttc = float(invoice_data.get("total_ttc", 0))
    days = int(invoice_data.get("days_overdue", 30))
    penalties = calculate_overdue_penalties(total_ttc, days)

    body_text = f"""
    Madame, Monsieur,<br/><br/>
    Sauf erreur ou omission de notre part, nous constatons que la facture n° <b>{inv_num}</b>, 
    émise au titre des travaux réalisés pour votre compte et échue depuis <b>{days} jours</b>, demeure à ce jour impayée.<br/><br/>
    Par la présente, nous vous mettons formellement en demeure de nous régler la somme principale due, 
    majorée de plein droit des pénalités de retard légales et de l'indemnité forfaitaire de recouvrement (Article L.441-10 du Code de commerce).
    """
    story.append(Paragraph(body_text, normal_style))
    story.append(Spacer(1, 15))

    # Tableau du décompte
    table_data = [
        [Paragraph("<b>DÉSIGNATION DE LA CRÉANCE</b>", bold_style), Paragraph("<b>MONTANT</b>", bold_style)],
        [Paragraph(f"Facture principale N° {inv_num}", normal_style), Paragraph(f"{total_ttc:.2f} € TTC", normal_style)],
        [Paragraph(f"Pénalités de retard légales (taux légal x3 sur {days} jours)", normal_style), Paragraph(f"{penalties['interest_amount']:.2f} €", normal_style)],
        [Paragraph("Indemnité forfaitaire légale pour frais de recouvrement (Art. D.441-5 C.Com)", normal_style), Paragraph(f"{penalties['fixed_indemnity']:.2f} €", normal_style)],
        [Paragraph("<b>TOTAL EXIGIBLE EN PRINCIPAL ET PÉNALITÉS</b>", bold_style), Paragraph(f"<b>{penalties['total_due_with_penalties']:.2f} € TTC</b>", bold_style)],
    ]

    calc_table = Table(table_data, colWidths=[380, 130])
    calc_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#f1f5f9")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor("#fef2f2")),
        ('TEXTCOLOR', (0,-1), (-1,-1), colors.HexColor("#991b1b")),
        ('PADDING', (0,0), (-1,-1), 6),
        ('ALIGN', (1,0), (1,-1), 'RIGHT'),
    ]))
    story.append(calc_table)
    story.append(Spacer(1, 20))

    conclusion_text = f"""
    À défaut de règlement intégral de la somme de <b>{penalties['total_due_with_penalties']:.2f} €</b> dans un délai de <b>huit (8) jours</b> à compter de la réception de la présente, 
    nous transmettrons ce dossier sans autre préavis à notre service contentieux / commissaire de justice territorialement compétent afin d'engager 
    une procédure d'injonction de payer devant le Tribunal compétent (frais de justice et dépens restant à votre charge exclusive).
    <br/><br/>
    Dans l'attente de votre prompt règlement,<br/><br/>
    <b>La Direction / Service Recouvrement</b>
    """
    story.append(Paragraph(conclusion_text, normal_style))

    doc.build(story)
    return buffer.getvalue()


@router.get("/pending")
def get_pending_reminders(
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """
    Récupère la file d'attente des factures en retard strictement pour le tenant authentifié
    avec calcul automatique des pénalités L.441-10.
    """
    sql = text("""
        SELECT i.id, i.invoice_number, i.total_ttc, i.status, i.issue_date, i.due_date,
               CURRENT_DATE - i.due_date AS days_overdue,
               c.name as client_name, c.email as client_email, c.phone as client_phone
        FROM invoices i
        LEFT JOIN clients c ON i.client_id = c.id
        WHERE i.tenant_id = :t
          AND i.status NOT IN ('paid', 'cancelled')
          AND i.due_date < CURRENT_DATE
        ORDER BY days_overdue DESC
    """)
    rows = db.execute(sql, {"t": tenant_id}).mappings().all()

    items = []
    total_unpaid = 0.0
    total_penalties = 0.0

    for r in rows:
        amount = float(r["total_ttc"] or 0)
        days = max(1, int(r["days_overdue"] or 1))
        penalties = calculate_overdue_penalties(amount, days)

        total_unpaid += amount
        total_penalties += (penalties["interest_amount"] + penalties["fixed_indemnity"])

        items.append({
            "invoice_id": str(r["id"]),
            "invoice_number": r["invoice_number"],
            "client_name": r["client_name"] or "Client",
            "client_email": r["client_email"] or "client@artisanflow.fr",
            "client_phone": r["client_phone"] or "",
            "total_ttc": amount,
            "due_date": str(r["due_date"]),
            "days_overdue": days,
            "level": penalties["level"],
            "interest_amount": penalties["interest_amount"],
            "fixed_indemnity": penalties["fixed_indemnity"],
            "total_with_penalties": penalties["total_due_with_penalties"]
        })

    return {
        "count": len(items),
        "total_principal_unpaid": round(total_unpaid, 2),
        "total_penalties_applicable": round(total_penalties, 2),
        "total_recoverable": round(total_unpaid + total_penalties, 2),
        "items": items
    }


@router.get("/{invoice_id}/formal-notice-pdf")
def download_formal_notice_pdf(
    invoice_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """
    Télécharge la lettre de mise en demeure en PDF officiel (vérification stricte de tenant).
    """
    inv = db.execute(text("""
        SELECT i.*, CURRENT_DATE - i.due_date as days_overdue
        FROM invoices i 
        WHERE i.id = :id AND i.tenant_id = :t
    """), {"id": invoice_id, "t": tenant_id}).mappings().first()

    if not inv:
        raise HTTPException(status_code=404, detail="Facture introuvable ou accès non autorisé.")

    client = None
    if inv.get("client_id"):
        client = db.execute(
            text("SELECT * FROM clients WHERE id = :id AND tenant_id = :t"),
            {"id": inv["client_id"], "t": tenant_id}
        ).mappings().first()
    client_data = dict(client) if client else {}

    comp = db.execute(
        text("SELECT * FROM company_settings WHERE tenant_id = :t LIMIT 1"),
        {"t": tenant_id}
    ).mappings().first()
    comp_data = dict(comp) if comp else {}

    pdf_bytes = generate_formal_notice_pdf(dict(inv), comp_data, client_data)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Mise_En_Demeure_{inv['invoice_number']}.pdf"}
    )


@router.post("/send/{invoice_id}")
def send_reminder_action(
    invoice_id: str,
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    """
    Envoie l'email de relance adapté au niveau de retard (Niveau 1, 2 ou 3 avec LRAR PDF).
    Accès strictement réservé au tenant propriétaire de la facture.
    """
    inv = db.execute(text("""
        SELECT i.*, CURRENT_DATE - i.due_date as days_overdue
        FROM invoices i 
        WHERE i.id = :id AND i.tenant_id = :t
    """), {"id": invoice_id, "t": tenant_id}).mappings().first()

    if not inv:
        raise HTTPException(status_code=404, detail="Facture introuvable ou accès non autorisé.")

    client = None
    if inv.get("client_id"):
        client = db.execute(
            text("SELECT * FROM clients WHERE id = :id AND tenant_id = :t"),
            {"id": inv["client_id"], "t": tenant_id}
        ).mappings().first()
    client_data = dict(client) if client else {}

    comp = db.execute(
        text("SELECT * FROM company_settings WHERE tenant_id = :t LIMIT 1"),
        {"t": tenant_id}
    ).mappings().first()
    comp_data = dict(comp) if comp else {}

    amount = float(inv["total_ttc"] or 0)
    days = max(1, int(inv.get("days_overdue") or 1))
    pen = calculate_overdue_penalties(amount, days)

    to_email = client_data.get("email") or "client@artisanflow.fr"
    client_name = client_data.get("name") or "Madame, Monsieur"
    inv_num = inv["invoice_number"]

    attachments = []

    if pen["level"] == 3:
        # Niveau 3 : Mise en demeure avec PDF
        title = f"🔴 MISE EN DEMEURE : Facture impayée #{inv_num}"
        message = f"Malgré nos précédentes relances, la facture #{inv_num} échue depuis {days} jours reste impayée. Veuillez trouver ci-joint votre lettre officielle de mise en demeure de payer sous huitaine avant transmission à notre service contentieux."
        pdf_bytes = generate_formal_notice_pdf(dict(inv), comp_data, client_data)
        attachments.append({"filename": f"Mise_En_Demeure_{inv_num}.pdf", "content": pdf_bytes})
    elif pen["level"] == 2:
        # Niveau 2 : Relance ferme
        title = f"🟠 Relance ferme : Facture #{inv_num} en retard ({days} jours)"
        message = f"Nous constatons un retard de paiement de {days} jours sur votre facture #{inv_num}. Conformément à l'article L.441-10 du Code de commerce, des pénalités de retard et l'indemnité forfaitaire de 40 € sont désormais applicables."
    else:
        # Niveau 1 : Relance amiable
        title = f"🔵 Rappel amiable : Facture #{inv_num}"
        message = f"Sauf erreur de notre part, le règlement de la facture #{inv_num} (échue le {inv['due_date']}) ne nous est pas parvenu. Nous vous remercions de bien vouloir régulariser votre situation."

    html = build_email_template(
        title=title,
        recipient_name=client_name,
        main_message=message,
        details={
            "Facture N°": inv_num,
            "Montant Principal": f"{amount:.2f} € TTC",
            "Jours de dépassement": f"{days} jours",
            "Pénalités applicables": f"{(pen['interest_amount'] + pen['fixed_indemnity']):.2f} €",
            "Total réclamé": f"{pen['total_due_with_penalties']:.2f} € TTC"
        },
        company_name=comp_data.get("company_name", "ArtisanFlow BTP")
    )

    res = send_email_with_attachments(
        to_email=to_email,
        subject=title,
        html_content=html,
        attachments=attachments
    )

    return {
        "success": True,
        "level": pen["level"],
        "days_overdue": days,
        "recipient": to_email,
        "penalties": pen,
        "email_status": res
    }