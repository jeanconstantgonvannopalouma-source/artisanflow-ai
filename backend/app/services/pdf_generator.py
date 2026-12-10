import io
import json
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm

PRIMARY_COLOR = colors.HexColor('#1e3a8a')
SECONDARY_COLOR = colors.HexColor('#0284c7')
TEXT_DARK = colors.HexColor('#0f172a')
TEXT_MUTED = colors.HexColor('#64748b')
BG_LIGHT = colors.HexColor('#f8fafc')
BORDER_COLOR = colors.HexColor('#e2e8f0')

def _get_base_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle('CustomTitle', fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=PRIMARY_COLOR))
    styles.add(ParagraphStyle('LegalText', fontName='Helvetica', fontSize=7.5, leading=10, textColor=TEXT_MUTED))
    styles.add(ParagraphStyle('BodyDark', fontName='Helvetica', fontSize=9, leading=12, textColor=TEXT_DARK))
    styles.add(ParagraphStyle('BodyDarkBold', fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=TEXT_DARK))
    styles.add(ParagraphStyle('TableHeader', fontName='Helvetica-Bold', fontSize=8.5, leading=11, textColor=colors.white))
    styles.add(ParagraphStyle('TableCell', fontName='Helvetica', fontSize=8.5, leading=11, textColor=TEXT_DARK))
    styles.add(ParagraphStyle('TableCellBold', fontName='Helvetica-Bold', fontSize=8.5, leading=11, textColor=TEXT_DARK))
    return styles

def generate_quote_pdf(quote: dict, settings: dict = None, client: dict = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=1.5*cm, rightMargin=1.5*cm, topMargin=1.5*cm, bottomMargin=1.5*cm
    )
    styles = _get_base_styles()
    story = []

    sett = settings or {}
    company_name = sett.get('company_name') or 'Artisan Pro SARL'
    trade_type = sett.get('trade') or sett.get('trade_type') or 'Plomberie - Chauffage - Électricité'
    company_address = sett.get('address') or '15 Rue des Artisans, 75011 Paris'
    company_phone = sett.get('phone') or '01 42 68 00 00'
    company_email = sett.get('email') or 'contact@artisanpro.fr'
    siret = sett.get('siret') or '894 561 230 00018'
    vat_number = sett.get('vat_number') or 'FR 32 894561230'
    insurance_name = sett.get('decennial_insurance_name') or sett.get('insurance_name') or sett.get('decennial_insurer') or 'AXA Assurances Pro'
    insurance_policy = sett.get('decennial_policy') or sett.get('insurance_policy') or 'POL-DEC-8849201'
    insurance_area = sett.get('decennial_coverage_area') or sett.get('decennial_zone') or 'France Métropolitaine'
    iban = sett.get('iban') or 'FR76 3000 4000 5000 6000 7000 890'

    q_number = quote.get('quote_number') or quote.get('number') or quote.get('invoice_number') or 'DEV-2026-001'
    is_invoice = 'FAC' in q_number or 'facture' in str(quote.get('document_type', '')).lower() or quote.get('is_invoice', False)
    doc_title = "FACTURE" if is_invoice else "DEVIS"
    q_date = str(quote.get('issue_date') or datetime.now().strftime('%d/%m/%Y'))

    client_name = quote.get('client_name') or (client or {}).get('name') or 'Client Particulier'
    client_address = quote.get('address') or (client or {}).get('address') or 'Adresse de chantier'
    client_phone = quote.get('client_phone') or (client or {}).get('phone') or ''

    # Header Document
    header_data = [
        [
            Paragraph(f'<b>{company_name}</b><br/>{trade_type}<br/>{company_address}<br/>Tél: {company_phone}<br/>Email: {company_email}<br/>SIRET: {siret} | N° TVA: {vat_number}', styles['LegalText']),
            Paragraph(f'<font size=18 color="#1e3a8a"><b>{doc_title}</b></font><br/><b>N° {q_number}</b><br/>Date : {q_date}<br/>Validité : 30 jours', styles['BodyDark'])
        ]
    ]
    t_header = Table(header_data, colWidths=[10*cm, 8*cm])
    t_header.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (1,0), (1,0), 'RIGHT'),
    ]))
    story.append(t_header)
    story.append(Spacer(1, 0.4*cm))

    # Bloc Client
    client_box = [
        [Paragraph(f'<b>DESTINATAIRE :</b><br/><font size=10><b>{client_name}</b></font><br/>{client_address}' + (f'<br/>Tél: {client_phone}' if client_phone else ''), styles['BodyDark'])]
    ]
    t_client = Table(client_box, colWidths=[18*cm])
    t_client.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), BG_LIGHT),
        ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 7),
        ('BOTTOMPADDING', (0,0), (-1,-1), 7),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(t_client)
    story.append(Spacer(1, 0.4*cm))

    # Lignes chiffrées
    items = quote.get('items') or []
    if isinstance(items, str):
        try:
            items = json.loads(items)
        except Exception:
            items = []

    table_data = [
        [
            Paragraph('Désignation des prestations et fournitures', styles['TableHeader']),
            Paragraph('Qté', styles['TableHeader']),
            Paragraph('Unité', styles['TableHeader']),
            Paragraph('Prix Unit. HT', styles['TableHeader']),
            Paragraph('TVA', styles['TableHeader']),
            Paragraph('Total HT', styles['TableHeader'])
        ]
    ]

    for it in items:
        title = it.get('title') or it.get('description') or 'Prestation BTP'
        desc = it.get('description', '') if it.get('title') else ''
        full_text = f'<b>{title}</b>' + (f'<br/><font color="#64748b" size=7.5>{desc}</font>' if desc and desc != title else '')
        qty = float(it.get('quantity') or 1.0)
        unit = str(it.get('unit') or 'u')
        pu = float(it.get('unit_price_ht') or 0.0)
        tva = float(it.get('vat_rate') or 10.0)
        tot = float(it.get('total_ht') or (qty * pu))

        table_data.append([
            Paragraph(full_text, styles['TableCell']),
            Paragraph(f'{qty:g}', styles['TableCell']),
            Paragraph(unit, styles['TableCell']),
            Paragraph(f'{pu:.2f} €', styles['TableCell']),
            Paragraph(f'{tva:.1f}%', styles['TableCell']),
            Paragraph(f'{tot:.2f} €', styles['TableCellBold']),
        ])

    t_items = Table(table_data, colWidths=[8.5*cm, 1.5*cm, 1.5*cm, 2.3*cm, 1.7*cm, 2.5*cm])
    t_items.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY_COLOR),
        ('ALIGN', (1,0), (-1,-1), 'CENTER'),
        ('ALIGN', (3,0), (3,-1), 'RIGHT'),
        ('ALIGN', (5,0), (5,-1), 'RIGHT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_items)
    story.append(Spacer(1, 0.3*cm))

    # Récapitulatif Totaux
    tot_ht = float(quote.get('total_ht') or (quote.get('amount_ht_cents', 0) / 100.0) or 0.0)
    tot_tva = float(quote.get('total_tva') or (quote.get('vat_amount_cents', 0) / 100.0) or (tot_ht * 0.10))
    tot_ttc = float(quote.get('total_ttc') or (quote.get('amount_ttc_cents', 0) / 100.0) or (tot_ht + tot_tva))

    totals_data = [
        ['', Paragraph('Total Général HT :', styles['BodyDarkBold']), Paragraph(f'{tot_ht:.2f} €', styles['BodyDarkBold'])],
        ['', Paragraph('Total TVA :', styles['BodyDark']), Paragraph(f'{tot_tva:.2f} €', styles['BodyDark'])],
        ['', Paragraph('<font color="#1e3a8a" size=10><b>NET À PAYER TTC :</b></font>', styles['BodyDark']), Paragraph(f'<font color="#1e3a8a" size=11><b>{tot_ttc:.2f} €</b></font>', styles['BodyDark'])],
    ]
    t_totals = Table(totals_data, colWidths=[10*cm, 4.5*cm, 3.5*cm])
    t_totals.setStyle(TableStyle([
        ('ALIGN', (1,0), (-1,-1), 'RIGHT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LINEABOVE', (1,2), (2,2), 1, PRIMARY_COLOR),
    ]))
    story.append(t_totals)
    story.append(Spacer(1, 0.4*cm))

    # Bloc Pied de page & Mentions Légales BTP
    sig_status = quote.get('status')
    sig_text = '<b>DOCUMENT ACCEPTÉ ET SIGNÉ ÉLECTRONIQUEMENT</b>' if sig_status in ['signed', 'accepted', 'completed', 'paid'] else 'Date et Signature du client précédées de la mention "Bon pour accord" :'

    footer_data = [
        [
            Paragraph(
                f'<b>Assurance Décennale :</b> {insurance_name} - Police n° {insurance_policy} ({insurance_area})<br/>'
                f'<b>Règlement :</b> IBAN {iban}<br/>'
                f'Conditions : Acompte 30% à la commande, solde à réception de travaux.<br/>'
                f'Pénalités de retard : 3 fois le taux d’intérêt légal. Indemnité forfaitaire de recouvrement : 40 € (Art. L.441-10 C. com).',
                styles['LegalText']
            ),
            Paragraph(f'<font size=8>{sig_text}</font><br/><br/><br/>', styles['LegalText'])
        ]
    ]
    t_footer = Table(footer_data, colWidths=[11*cm, 7*cm])
    t_footer.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOX', (1,0), (1,0), 1, BORDER_COLOR),
        ('BACKGROUND', (1,0), (1,0), BG_LIGHT),
        ('PADDING', (1,0), (1,0), 5),
    ]))
    story.append(t_footer)

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

def generate_invoice_pdf(invoice: dict, settings: dict = None, client: dict = None) -> bytes:
    inv_copy = dict(invoice)
    inv_copy['quote_number'] = invoice.get('number') or invoice.get('invoice_number') or 'FAC-2026-001'
    inv_copy['is_invoice'] = True
    return generate_quote_pdf(inv_copy, settings, client)

generate_french_invoice_pdf = generate_invoice_pdf

def generate_cerfa_vat_pdf(invoice: dict, settings: dict = None, client: dict = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=1.5*cm, rightMargin=1.5*cm, topMargin=1.5*cm, bottomMargin=1.5*cm
    )
    styles = _get_base_styles()
    story = [
        Paragraph('ATTESTATION SIMPLIFIÉE DE TVA (CERFA N° 13948*05)', styles['CustomTitle']),
        Spacer(1, 0.5*cm),
        Paragraph('Article 279-0 bis du Code Général des Impôts - Travaux dans locaux d\'habitation achevés depuis plus de 2 ans.', styles['BodyDark']),
        Spacer(1, 0.8*cm),
        Paragraph(f'<b>Client :</b> {invoice.get("client_name", "Client Particulier")}', styles['BodyDarkBold']),
        Paragraph(f'<b>Adresse des travaux :</b> {invoice.get("client_address") or invoice.get("address", "Non spécifiée")}', styles['BodyDark']),
        Paragraph(f'<b>Facture N° :</b> {invoice.get("number", invoice.get("invoice_number", "FAC-2026-001"))}', styles['BodyDark']),
        Paragraph(f'<b>Montant TTC :</b> {float(invoice.get("total_ttc", 0.0)):.2f} €', styles['BodyDark']),
        Spacer(1, 0.8*cm),
        Paragraph('Je certifie sur l\'honneur que les travaux réalisés dans mon habitation de plus de 2 ans bénéficient du taux réduit de TVA à 10% (ou 5.5% pour les travaux d\'amélioration de la performance énergétique).', styles['BodyDark']),
        Spacer(1, 1.5*cm),
        Paragraph('Date et Signature du client :', styles['BodyDarkBold']),
    ]
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

def generate_intervention_pdf(intervention: dict, settings: dict = None, client: dict = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=1.5*cm, rightMargin=1.5*cm, topMargin=1.5*cm, bottomMargin=1.5*cm
    )
    styles = _get_base_styles()
    story = [
        Paragraph('RAPPORT & PROCÈS-VERBAL DE RÉCEPTION DE CHANTIER', styles['CustomTitle']),
        Spacer(1, 0.5*cm),
        Paragraph(f'<b>Client :</b> {intervention.get("client_name", "Client Particulier")}', styles['BodyDark']),
        Paragraph(f'<b>Adresse du chantier :</b> {intervention.get("address", "Non spécifiée")}', styles['BodyDark']),
        Paragraph(f'<b>Date de réalisation :</b> {intervention.get("scheduled_date", "")} à {intervention.get("scheduled_time", "")}', styles['BodyDark']),
        Spacer(1, 0.5*cm),
        Paragraph(f'<b>Objet des travaux :</b> {intervention.get("title", "Intervention BTP")}', styles['BodyDarkBold']),
        Paragraph(f'<b>Notes & Constats :</b> {intervention.get("notes", "Intervention réalisée conformément aux règles de l\'art.")}', styles['BodyDark']),
        Spacer(1, 1.5*cm),
        Paragraph(f'<b>Signataire :</b> {intervention.get("signer_name", "Le Client")}', styles['BodyDarkBold']),
        Paragraph('Signature du client (Bon pour réception des travaux sans réserve - Déclenchement Garantie Décennale) :', styles['BodyDarkBold']),
    ]
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

class PDFGenerator:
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
    def generate_cerfa_vat_pdf(self, invoice: dict, settings: dict = None, client: dict = None) -> bytes:
        return generate_cerfa_vat_pdf(invoice, settings, client)
    def generate_cerfa_13948_pdf(self, invoice: dict, settings: dict = None, client: dict = None) -> bytes:
        return generate_cerfa_vat_pdf(invoice, settings, client)
    def generate_intervention(self, intervention: dict, settings: dict = None, client: dict = None) -> bytes:
        return generate_intervention_pdf(intervention, settings, client)
    def generate_intervention_pdf(self, intervention: dict, settings: dict = None, client: dict = None) -> bytes:
        return generate_intervention_pdf(intervention, settings, client)

pdf_generator = PDFGenerator()
