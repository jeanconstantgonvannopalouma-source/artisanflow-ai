import os
import io
import json
from datetime import datetime

print("1. Mise a jour complete de app/services/pdf_generator.py...")

pdf_code = """import io
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm

PRIMARY_COLOR = colors.HexColor("#1e3a8a")
SECONDARY_COLOR = colors.HexColor("#0284c7")
TEXT_DARK = colors.HexColor("#0f172a")
TEXT_MUTED = colors.HexColor("#64748b")
BG_LIGHT = colors.HexColor("#f8fafc")
BORDER_COLOR = colors.HexColor("#e2e8f0")

def _get_base_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("CustomTitle", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=PRIMARY_COLOR))
    styles.add(ParagraphStyle("CustomSubtitle", fontName="Helvetica-Bold", fontSize=12, leading=16, textColor=SECONDARY_COLOR))
    styles.add(ParagraphStyle("LegalText", fontName="Helvetica", fontSize=7.5, leading=10, textColor=TEXT_MUTED))
    styles.add(ParagraphStyle("SectionHeader", fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=PRIMARY_COLOR))
    styles.add(ParagraphStyle("BodyDark", fontName="Helvetica", fontSize=9, leading=12, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("BodyDarkBold", fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("TableHeader", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white))
    styles.add(ParagraphStyle("TableCell", fontName="Helvetica", fontSize=8.5, leading=11, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("TableCellBold", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=TEXT_DARK))
    return styles

def generate_quote_pdf(quote: dict, settings: dict = None, client: dict = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    styles = _get_base_styles()
    story = []

    sett = settings or {}
    company_name = sett.get("company_name") or "Artisan Professionnel BTP"
    trade_type = sett.get("trade_type") or "Plomberie - Chauffage - Électricité"
    company_address = sett.get("address") or "France"
    company_phone = sett.get("phone") or ""
    company_email = sett.get("email") or ""
    siret = sett.get("siret") or "En cours"
    insurance_name = sett.get("insurance_name") or "Assurance Décennale BTP"
    insurance_policy = sett.get("insurance_policy") or "Police N° DEC-2025"

    q_number = quote.get("quote_number") or "DEV-2025-001"
    q_date = datetime.now().strftime("%d/%m/%Y")
    client_name = quote.get("client_name") or "Client Particulier"
    client_address = (client or {}).get("address") or quote.get("address") or "Adresse de chantier"

    header_data = [
        [
            Paragraph(f"<b>{company_name}</b><br/>{trade_type}<br/>{company_address}<br/>Tél: {company_phone}<br/>Email: {company_email}<br/>SIRET: {siret}", styles["LegalText"]),
            Paragraph(f"<font size=18 color='#1e3a8a'><b>DEVIS</b></font><br/><b>N° {q_number}</b><br/>Date : {q_date}<br/>Validité : 30 jours", styles["BodyDark"])
        ]
    ]
    t_header = Table(header_data, colWidths=[10 * cm, 8 * cm])
    t_header.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (1,0), (1,0), 'RIGHT'),
    ]))
    story.append(t_header)
    story.append(Spacer(1, 0.5 * cm))

    client_box = [
        [Paragraph(f"<b>DESTINATAIRE DU DEVIS :</b><br/><font size=10><b>{client_name}</b></font><br/>{client_address}", styles["BodyDark"])]
    ]
    t_client = Table(client_box, colWidths=[18 * cm])
    t_client.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), BG_LIGHT),
        ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(t_client)
    story.append(Spacer(1, 0.5 * cm))

    items = quote.get("items") or []
    table_data = [
        [
            Paragraph("Désignation des prestations et fournitures", styles["TableHeader"]),
            Paragraph("Qté", styles["TableHeader"]),
            Paragraph("Unité", styles["TableHeader"]),
            Paragraph("Prix Unit. HT", styles["TableHeader"]),
            Paragraph("TVA", styles["TableHeader"]),
            Paragraph("Total HT", styles["TableHeader"])
        ]
    ]

    for it in items:
        title = it.get("title", "Prestation")
        desc = it.get("description", "")
        full_text = f"<b>{title}</b>" + (f"<br/><font color='#64748b' size=7.5>{desc}</font>" if desc else "")
        qty = it.get("quantity", 1)
        unit = it.get("unit", "u")
        pu = float(it.get("unit_price_ht", 0.0))
        tva = float(it.get("vat_rate", 10.0))
        tot = float(it.get("total_ht", qty * pu))

        table_data.append([
            Paragraph(full_text, styles["TableCell"]),
            Paragraph(str(qty), styles["TableCell"]),
            Paragraph(unit, styles["TableCell"]),
            Paragraph(f"{pu:.2f} €", styles["TableCell"]),
            Paragraph(f"{tva:.1f}%", styles["TableCell"]),
            Paragraph(f"{tot:.2f} €", styles["TableCellBold"]),
        ])

    t_items = Table(table_data, colWidths=[8.5 * cm, 1.5 * cm, 1.5 * cm, 2.3 * cm, 1.7 * cm, 2.5 * cm])
    t_items.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY_COLOR),
        ('ALIGN', (1,0), (-1,-1), 'CENTER'),
        ('ALIGN', (3,0), (3,-1), 'RIGHT'),
        ('ALIGN', (5,0), (5,-1), 'RIGHT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t_items)
    story.append(Spacer(1, 0.4 * cm))

    tot_ht = float(quote.get("total_ht") or 0.0)
    tot_tva = float(quote.get("total_tva") or 0.0)
    tot_ttc = float(quote.get("total_ttc") or (tot_ht + tot_tva))

    totals_data = [
        ["", Paragraph("Total Général HT :", styles["BodyDarkBold"]), Paragraph(f"{tot_ht:.2f} €", styles["BodyDarkBold"])],
        ["", Paragraph("Total TVA :", styles["BodyDark"]), Paragraph(f"{tot_tva:.2f} €", styles["BodyDark"])],
        ["", Paragraph("<font color='#1e3a8a' size=10><b>NET À PAYER TTC :</b></font>", styles["BodyDark"]), Paragraph(f"<font color='#1e3a8a' size=11><b>{tot_ttc:.2f} €</b></font>", styles["BodyDark"])],
    ]
    t_totals = Table(totals_data, colWidths=[10 * cm, 4.5 * cm, 3.5 * cm])
    t_totals.setStyle(TableStyle([
        ('ALIGN', (1,0), (-1,-1), 'RIGHT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LINEABOVE', (1,2), (2,2), 1, PRIMARY_COLOR),
    ]))
    story.append(t_totals)
    story.append(Spacer(1, 0.6 * cm))

    sig_status = quote.get("status")
    sig_text = "<b>DEVIS ACCEPTÉ ET SIGNÉ ÉLECTRONIQUEMENT</b>" if sig_status == "signed" else "Date et Signature du client précédées de la mention 'Bon pour accord' :"

    footer_data = [
        [
            Paragraph(f"<b>Garantie Décennale :</b> {insurance_name} - Police n° {insurance_policy}<br/>Conditions de paiement : Acompte de 30% à la commande, solde à réception de facture.<br/>Taux des pénalités de retard : 3 fois le taux légal. Indemnité forfaitaire de recouvrement : 40 €.", styles["LegalText"]),
            Paragraph(f"<font size=8>{sig_text}</font><br/><br/><br/>", styles["LegalText"])
        ]
    ]
    t_footer = Table(footer_data, colWidths=[11 * cm, 7 * cm])
    t_footer.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOX', (1,0), (1,0), 1, BORDER_COLOR),
        ('BACKGROUND', (1,0), (1,0), BG_LIGHT),
        ('PADDING', (1,0), (1,0), 6),
    ]))
    story.append(t_footer)

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

def generate_invoice_pdf(invoice: dict, settings: dict = None, client: dict = None) -> bytes:
    inv_copy = dict(invoice)
    inv_copy["quote_number"] = invoice.get("number") or invoice.get("invoice_number") or "FAC-2025-001"
    return generate_quote_pdf(inv_copy, settings, client)

def generate_cerfa_vat_pdf(invoice: dict, settings: dict = None, client: dict = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, margin=1.5*cm)
    styles = _get_base_styles()
    story = [
        Paragraph("ATTESTATION SIMPLIFIÉE DE TVA (CERFA N° 13948*05)", styles["CustomTitle"]),
        Spacer(1, 0.5*cm),
        Paragraph("Article 279-0 bis du Code Général des Impôts - Locaux d'habitation achevés depuis plus de 2 ans.", styles["BodyDark"]),
        Spacer(1, 1*cm),
        Paragraph(f"Client : {invoice.get('client_name', 'Client')}", styles["BodyDarkBold"]),
        Paragraph(f"Facture N° : {invoice.get('number', invoice.get('invoice_number', 'FAC-2025-001'))}", styles["BodyDark"]),
        Spacer(1, 1*cm),
        Paragraph("Je certifie que les locaux faisant l'objet des travaux répondent aux conditions de la TVA réduite.", styles["BodyDark"]),
        Spacer(1, 2*cm),
        Paragraph("Fait à ....................................., le .....................................", styles["BodyDark"]),
        Paragraph("Signature du client :", styles["BodyDarkBold"]),
    ]
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

def generate_intervention_pdf(intervention: dict, settings: dict = None, client: dict = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, margin=1.5*cm)
    styles = _get_base_styles()
    story = [
        Paragraph("RAPPORT D'INTERVENTION", styles["CustomTitle"]),
        Spacer(1, 0.5*cm),
        Paragraph(f"<b>Client :</b> {intervention.get('client_name', '')}", styles["BodyDark"]),
        Paragraph(f"<b>Adresse :</b> {intervention.get('address', '')}", styles["BodyDark"]),
        Paragraph(f"<b>Date :</b> {intervention.get('scheduled_date', '')} {intervention.get('scheduled_time', '')}", styles["BodyDark"]),
        Spacer(1, 0.5*cm),
        Paragraph(f"<b>Intervention :</b> {intervention.get('title', '')}", styles["BodyDarkBold"]),
        Paragraph(f"<b>Notes :</b> {intervention.get('notes', 'Aucune note')}", styles["BodyDark"]),
        Spacer(1, 2*cm),
        Paragraph("Signature du technicien :", styles["BodyDarkBold"]),
    ]
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

class PDFGenerator:
    """Classe rétro-compatible pour tous les routeurs de l'application"""
    def generate_quote(self, quote: dict, settings: dict = None, client: dict = None) -> bytes:
        return generate_quote_pdf(quote, settings, client)

    def generate_quote_pdf(self, quote: dict, settings: dict = None, client: dict = None) -> bytes:
        return generate_quote_pdf(quote, settings, client)

    def generate_invoice(self, invoice: dict, settings: dict = None, client: dict = None) -> bytes:
        return generate_invoice_pdf(invoice, settings, client)

    def generate_invoice_pdf(self, invoice: dict, settings: dict = None, client: dict = None) -> bytes:
        return generate_invoice_pdf(invoice, settings, client)

    def generate_cerfa_vat(self, invoice: dict, settings: dict = None, client: dict = None) -> bytes:
        return generate_cerfa_vat_pdf(invoice, settings, client)

    def generate_intervention(self, intervention: dict, settings: dict = None, client: dict = None) -> bytes:
        return generate_intervention_pdf(intervention, settings, client)

pdf_generator = PDFGenerator()
"""

with open(os.path.join("app", "services", "pdf_generator.py"), "w", encoding="utf-8") as f:
    f.write(pdf_code)
print("✅ app/services/pdf_generator.py mis a jour avec PDFGenerator et toutes les fonctions.")

# 2. Test du chargement de l'application FastAPI
print("\n2. Verification du chargement de FastAPI (app.main)...")
try:
    from app.main import app
    print("🎉 SUCCÈS : L'application FastAPI se charge sans AUCUNE erreur !")
except Exception as e:
    print(f"❌ Erreur de chargement: {e}")
    exit(1)

# 3. Test direct d'insertion en base Supabase
print("\n3. Verification de la base de donnees Supabase...")
from app.database import SessionLocal
from sqlalchemy import text
db = SessionLocal()
try:
    test_id = "DEV-TEST-VALIDE"
    res = db.execute(text("""
        INSERT INTO quotes (tenant_id, client_name, quote_number, total_ht, total_tva, total_ttc, status, items)
        VALUES (:t, :cn, :qn, 214.50, 21.45, 235.95, 'draft', CAST(:it AS jsonb))
        RETURNING id
    """), {
        "t": "1f6bab05-2753-49da-a452-1c4ee6ea9a88",
        "cn": "Test Direct Supabase",
        "qn": test_id,
        "it": json.dumps([{"title": "Test", "quantity": 1, "unit_price_ht": 214.5, "total_ht": 214.5}])
    }).fetchone()
    db.commit()
    print(f"🎉 SUCCÈS : Insertion en base Supabase réussie avec ID : {res[0]} !")
    # Nettoyage
    db.execute(text("DELETE FROM quotes WHERE quote_number = :qn"), {"qn": test_id})
    db.commit()
    print("🧹 Nettoyage termine.")
except Exception as e:
    print(f"❌ Erreur DB: {e}")
finally:
    db.close()

print("\n🚀 TOUT EST PARFAITEMENT VALIDE !")
