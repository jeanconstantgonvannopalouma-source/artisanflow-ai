import io
import json
from datetime import datetime
from collections import defaultdict
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm

# Palette de couleurs BTP Corporate
PRIMARY_COLOR = colors.HexColor("#0f2a4a")     # Bleu marine profond BTP
SECONDARY_COLOR = colors.HexColor("#0284c7")   # Bleu cyan technique
ACCENT_EMERALD = colors.HexColor("#059669")    # Vert validation
TEXT_DARK = colors.HexColor("#0f172a")         # Noir ardoise
TEXT_MUTED = colors.HexColor("#475569")        # Gris secondaire
BG_LIGHT = colors.HexColor("#f8fafc")          # Fond clair
BG_HEADER = colors.HexColor("#f1f5f9")         # Fond en-tête tableau
BORDER_COLOR = colors.HexColor("#cbd5e1")      # Bordures soignées

def _format_date(val) -> str:
    if not val:
        return datetime.now().strftime("%d/%m/%Y")
    if isinstance(val, datetime):
        return val.strftime("%d/%m/%Y")
    s = str(val)[:10]
    try:
        parts = s.split("-")
        if len(parts) == 3:
            return f"{parts[2]}/{parts[1]}/{parts[0]}"
    except Exception:
        pass
    return s

def _get_base_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("DocTitle", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=PRIMARY_COLOR))
    styles.add(ParagraphStyle("DocHeaderRightTitle", fontName="Helvetica-Bold", fontSize=13, leading=17, alignment=2, textColor=PRIMARY_COLOR))
    styles.add(ParagraphStyle("DocHeaderRightDetails", fontName="Helvetica", fontSize=8.5, leading=12, alignment=2, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("DocSubTitle", fontName="Helvetica", fontSize=9, leading=13, textColor=TEXT_MUTED))
    styles.add(ParagraphStyle("CompanyHeader", fontName="Helvetica-Bold", fontSize=11, leading=15, textColor=PRIMARY_COLOR))
    styles.add(ParagraphStyle("CompanyDetails", fontName="Helvetica", fontSize=8.5, leading=12, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("ClientHeader", fontName="Helvetica-Bold", fontSize=9.5, leading=13, textColor=PRIMARY_COLOR))
    styles.add(ParagraphStyle("ClientDetails", fontName="Helvetica", fontSize=8.5, leading=12, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("SectionTitle", fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=PRIMARY_COLOR))
    styles.add(ParagraphStyle("TableHeader", fontName="Helvetica-Bold", fontSize=8, leading=11, textColor=colors.white))
    styles.add(ParagraphStyle("ItemTitle", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("ItemDesc", fontName="Helvetica", fontSize=7.5, leading=10, textColor=TEXT_MUTED))
    styles.add(ParagraphStyle("TableCell", fontName="Helvetica", fontSize=8, leading=11, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("TableCellBold", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("TotalLabel", fontName="Helvetica", fontSize=8.5, leading=12, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("TotalValue", fontName="Helvetica-Bold", fontSize=8.5, leading=12, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("TotalTTCStrong", fontName="Helvetica-Bold", fontSize=10.5, leading=13.5, textColor=PRIMARY_COLOR))
    styles.add(ParagraphStyle("LegalSmall", fontName="Helvetica", fontSize=6.8, leading=9.5, textColor=TEXT_MUTED))
    styles.add(ParagraphStyle("LegalSmallBold", fontName="Helvetica-Bold", fontSize=7, leading=9.5, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("SignBoxText", fontName="Helvetica", fontSize=7.5, leading=11, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("BankBoxTitle", fontName="Helvetica-Bold", fontSize=8.5, leading=12, textColor=PRIMARY_COLOR))
    styles.add(ParagraphStyle("BankBoxText", fontName="Helvetica", fontSize=7.5, leading=11, textColor=TEXT_DARK))
    return styles

def generate_quote_pdf(quote: dict, settings: dict = None, client: dict = None, tva_autoliquidation: bool = False) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.2 * cm,
        rightMargin=1.2 * cm,
        topMargin=1.2 * cm,
        bottomMargin=1.2 * cm,
    )
    styles = _get_base_styles()
    story = []

    sett = settings or {}

    # Données Entreprise
    company_name = sett.get("company_name") or "ArtisanFlow Rénovation BTP"
    raw_trade = sett.get("trade_type") or sett.get("trade") or "Plomberie - Chauffage - Électricité - Rénovation"
    trade_type = "Plomberie - Chauffage & Rénovation" if raw_trade.lower() == "plombier" else raw_trade.capitalize()
    company_address = sett.get("address") or "124 Avenue des Artisans, 75011 Paris"
    company_phone = sett.get("phone") or "06 12 34 56 78"
    company_email = sett.get("email") or "contact@artisanflow-btp.fr"
    siret = sett.get("siret") or "894 561 230 00018"
    vat_number = sett.get("vat_number") or "FR 89 894561230"
    insurance_name = sett.get("insurance_name") or sett.get("decennial_insurance_name") or "SMABTP Assurance Décennale"
    insurance_policy = sett.get("insurance_policy") or sett.get("decennial_policy") or "POL-2026-9941"
    coverage_area = sett.get("decennial_coverage_area") or "France Métropolitaine"
    bank_name = sett.get("bank_name") or "Crédit Agricole"
    iban = sett.get("iban") or "FR76 1820 6002 0001 2345 6789 012"
    bic = sett.get("bic") or "AGRIFRPP"

    # Données Document
    doc_number = str(quote.get("quote_number") or quote.get("invoice_number") or quote.get("number") or "DEV-2026-001")
    is_deposit_invoice = "FAC-AC" in doc_number or "acompte" in str(quote.get("type", "")).lower()
    is_invoice = doc_number.startswith("FAC") or "invoice" in str(quote.get("type", "")).lower() or is_deposit_invoice
    
    doc_date = _format_date(quote.get("issue_date") or quote.get("created_at"))
    due_date_str = _format_date(quote.get("due_date")) if quote.get("due_date") else "À réception"

    # Données Client
    client_name = quote.get("client_name") or (client or {}).get("name") or "M. Jean DUPONT"
    client_address = (client or {}).get("address") or quote.get("address") or quote.get("client_address") or "14 rue des Lilas, 75011 Paris"
    client_phone = (client or {}).get("phone") or quote.get("client_phone") or ""
    client_email = (client or {}).get("email") or quote.get("client_email") or ""

    # ========================================================
    # 1. EN-TÊTE : ARTISAN BTP + BLOC DOCUMENT OFFICIEL
    # ========================================================
    company_p = Paragraph(
        f"<b>{company_name}</b><br/>"
        f"<font color='#0284c7'><b>{trade_type}</b></font><br/>"
        f"{company_address}<br/>"
        f"Tél : {company_phone} | Email : {company_email}<br/>"
        f"SIRET : {siret} | N° TVA : {vat_number}",
        styles["CompanyDetails"]
    )

    if is_deposit_invoice:
        doc_type_label = "FACTURE D'ACOMPTE"
        date_label = "Date d'émission"
        validity_or_due = f"<b>Échéance :</b> {due_date_str}"
    elif is_invoice:
        doc_type_label = "FACTURE"
        date_label = "Date de facturation"
        validity_or_due = f"<b>Échéance :</b> {due_date_str}"
    else:
        doc_type_label = "DEVIS"
        date_label = "Date d'émission"
        validity_or_due = "<b>Durée de validité :</b> 30 jours"

    doc_info_p = Paragraph(
        f"<font color='#0f2a4a'><b>{doc_type_label} N° {doc_number}</b></font><br/>"
        f"<b>{date_label} :</b> {doc_date}<br/>"
        f"{validity_or_due}<br/>"
        f"<font color='#475569'><b>Réglementation :</b> Factur-X / DGFIP BTP</font>",
        styles["DocHeaderRightDetails"]
    )

    t_header = Table([[company_p, doc_info_p]], colWidths=[10.2 * cm, 8.4 * cm])
    t_header.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(t_header)
    story.append(Spacer(1, 0.3 * cm))
    story.append(HRFlowable(width="100%", thickness=1, color=PRIMARY_COLOR, spaceBefore=1, spaceAfter=6))

    # ========================================================
    # 2. ENCADRÉ CLIENT & LIEU DE CHANTIER
    # ========================================================
    client_content = Paragraph(
        f"<b>DESTINATAIRE / LIEU DU CHANTIER :</b><br/>"
        f"<font size=10 color='#0f2a4a'><b>{client_name}</b></font><br/>"
        f"<b>Adresse des travaux :</b> {client_address}"
        f"{f'<br/><b>Contact :</b> {client_phone}' if client_phone else ''}"
        f"{f' | <b>Email :</b> {client_email}' if client_email else ''}",
        styles["ClientDetails"]
    )
    t_client = Table([[client_content]], colWidths=[18.6 * cm])
    t_client.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), BG_LIGHT),
        ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(t_client)
    story.append(Spacer(1, 0.35 * cm))

    # ========================================================
    # 3. TABLEAU DES OUVRAGES & PRESTATIONS
    # ========================================================
    raw_items = quote.get("items") or []
    items = json.loads(raw_items) if isinstance(raw_items, str) else list(raw_items)

    table_data = [
        [
            Paragraph("Désignation détaillée des travaux & fournitures", styles["TableHeader"]),
            Paragraph("Qté", styles["TableHeader"]),
            Paragraph("Unité", styles["TableHeader"]),
            Paragraph("Prix Unit. HT", styles["TableHeader"]),
            Paragraph("TVA", styles["TableHeader"]),
            Paragraph("Total HT", styles["TableHeader"])
        ]
    ]

    # Ventilation TVA
    vat_breakdown = defaultdict(lambda: {"base_ht": 0.0, "amount_tva": 0.0})
    calc_total_ht = 0.0

    for it in items:
        ref = it.get("reference", "")
        title = it.get("title") or it.get("description") or "Prestation BTP"
        desc = it.get("description", "") if it.get("title") else ""
        full_text = f"<b>{title}</b>"
        if ref:
            full_text = f"<font color='#0284c7'><b>[{ref}]</b></font> " + full_text
        if desc and desc != title:
            full_text += f"<br/><font color='#475569'>{desc}</font>"

        qty = float(it.get("quantity") or 1.0)
        unit = str(it.get("unit") or "u")
        pu = float(it.get("unit_price_ht") or 0.0)
        tva_rate = float(it.get("vat_rate") or 10.0)
        line_tot = float(it.get("total_ht") or (qty * pu))

        calc_total_ht += line_tot
        line_tva = round(line_tot * (tva_rate / 100.0), 2)
        vat_breakdown[tva_rate]["base_ht"] += line_tot
        vat_breakdown[tva_rate]["amount_tva"] += line_tva

        table_data.append([
            Paragraph(full_text, styles["TableCell"]),
            Paragraph(f"{qty:g}", styles["TableCell"]),
            Paragraph(unit, styles["TableCell"]),
            Paragraph(f"{pu:.2f} €", styles["TableCell"]),
            Paragraph(f"{tva_rate:.1f} %", styles["TableCell"]),
            Paragraph(f"{line_tot:.2f} €", styles["TableCellBold"]),
        ])

    t_items = Table(table_data, colWidths=[9.0 * cm, 1.4 * cm, 1.5 * cm, 2.3 * cm, 1.8 * cm, 2.6 * cm])
    t_items.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY_COLOR),
        ('ALIGN', (1,0), (-1,-1), 'CENTER'),
        ('ALIGN', (3,0), (3,-1), 'RIGHT'),
        ('ALIGN', (5,0), (5,-1), 'RIGHT'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 5),
        ('RIGHTPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_items)
    story.append(Spacer(1, 0.35 * cm))

    # ========================================================
    # 4. TOTAUX & VENTILATION LÉGALE DE LA TVA MULTI-TAUX (CGI)
    # ========================================================
    tot_ht = float(quote.get("total_ht") if quote.get("total_ht") is not None else calc_total_ht)
    tot_tva = float(quote.get("total_tva") if quote.get("total_tva") is not None else sum(v["amount_tva"] for v in vat_breakdown.values()))
    tot_ttc = float(quote.get("total_ttc") if quote.get("total_ttc") is not None else (tot_ht + tot_tva))

    # Tableau de ventilation TVA
    vat_table_data = [
        [
            Paragraph("<b>Taux TVA</b>", styles["LegalSmallBold"]),
            Paragraph("<b>Base HT</b>", styles["LegalSmallBold"]),
            Paragraph("<b>Montant TVA</b>", styles["LegalSmallBold"])
        ]
    ]
    for rate, vals in sorted(vat_breakdown.items()):
        vat_table_data.append([
            Paragraph(f"TVA {rate:.1f} %", styles["LegalSmall"]),
            Paragraph(f"{vals['base_ht']:.2f} €", styles["LegalSmall"]),
            Paragraph(f"{vals['amount_tva']:.2f} €", styles["LegalSmall"]),
        ])

    t_vat_summary = Table(vat_table_data, colWidths=[2.8 * cm, 3.2 * cm, 3.2 * cm])
    t_vat_summary.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), BG_HEADER),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('ALIGN', (1,0), (-1,-1), 'RIGHT'),
        ('ALIGN', (2,0), (-1,-1), 'RIGHT'),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
    ]))

    # Tableau Récapitulatif Financier
    if is_deposit_invoice:
        # Base devis exact : Marché HT = tot_ht / 0.30, Marché TVA = tot_tva / 0.30, Marché TTC = tot_ttc / 0.30
        market_ht_est = round(tot_ht / 0.30, 2)
        market_tva_est = round(tot_tva / 0.30, 2)
        market_ttc_est = round(market_ht_est + market_tva_est, 2)
        balance_due = round(market_ttc_est - tot_ttc, 2)
        
        fin_table_data = [
            [Paragraph("TOTAL MARCHÉ RÉFÉRENCE TTC :", styles["TotalLabel"]), Paragraph(f"{market_ttc_est:.2f} €", styles["TotalValue"])],
            [Paragraph("TOTAL HT ACOMPTE (30%) :", styles["TotalLabel"]), Paragraph(f"{tot_ht:.2f} €", styles["TotalValue"])],
            [Paragraph("TOTAL TVA ACOMPTE :", styles["TotalLabel"]), Paragraph(f"{tot_tva:.2f} €", styles["TotalValue"])],
            [Paragraph("<b>NET À PAYER CE JOUR TTC :</b>", styles["TotalTTCStrong"]), Paragraph(f"<b>{tot_ttc:.2f} €</b>", styles["TotalTTCStrong"])],
            [Paragraph("<i>Solde restant dû sur travaux :</i>", styles["TotalLabel"]), Paragraph(f"<b>{balance_due:.2f} €</b>", styles["TotalValue"])],
        ]
    elif is_invoice:
        fin_table_data = [
            [Paragraph("TOTAL GÉNÉRAL HT :", styles["TotalLabel"]), Paragraph(f"{tot_ht:.2f} €", styles["TotalValue"])],
            [Paragraph("TOTAL TVA :", styles["TotalLabel"]), Paragraph(f"{tot_tva:.2f} €", styles["TotalValue"])],
            [Paragraph("<b>NET À PAYER TTC :</b>", styles["TotalTTCStrong"]), Paragraph(f"<b>{tot_ttc:.2f} €</b>", styles["TotalTTCStrong"])],
        ]
    else:
        deposit_30 = round(tot_ttc * 0.30, 2)
        solde_70 = round(tot_ttc - deposit_30, 2)
        fin_table_data = [
            [Paragraph("TOTAL GÉNÉRAL HT :", styles["TotalLabel"]), Paragraph(f"{tot_ht:.2f} €", styles["TotalValue"])],
            [Paragraph("TOTAL TVA :", styles["TotalLabel"]), Paragraph(f"{tot_tva:.2f} €", styles["TotalValue"])],
            [Paragraph("<b>NET À PAYER TTC :</b>", styles["TotalTTCStrong"]), Paragraph(f"<b>{tot_ttc:.2f} €</b>", styles["TotalTTCStrong"])],
            [Paragraph("<i>Acompte 30% à la commande :</i>", styles["TotalLabel"]), Paragraph(f"<b>{deposit_30:.2f} €</b>", styles["TotalValue"])],
            [Paragraph("<i>Solde à réception de chantier :</i>", styles["TotalLabel"]), Paragraph(f"{solde_70:.2f} €", styles["TotalValue"])],
        ]

    t_fin_summary = Table(fin_table_data, colWidths=[5.3 * cm, 3.5 * cm])
    t_fin_summary.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'RIGHT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LINEABOVE', (0,3 if is_deposit_invoice else 2), (1,3 if is_deposit_invoice else 2), 1, PRIMARY_COLOR),
        ('LINEBELOW', (0,3 if is_deposit_invoice else 2), (1,3 if is_deposit_invoice else 2), 1, PRIMARY_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 2.5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2.5),
    ]))

    t_recap = Table([[t_vat_summary, t_fin_summary]], colWidths=[9.4 * cm, 9.2 * cm])
    t_recap.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(t_recap)
    story.append(Spacer(1, 0.35 * cm))

    # ========================================================
    # 5. MENTIONS LÉGALES OBLIGATOIRES BTP & ENCADRÉ PAIEMENT / SIGNATURE
    # ========================================================
    legal_text = (
        f"<b>Régime fiscal :</b> <u>TVA acquittée sur les encaissements</u> (Art. 269 du Code Général des Impôts).<br/>"
        f"<b>Garantie Décennale & RCP :</b> {insurance_name} - Police n° <b>{insurance_policy}</b> (Zone : {coverage_area}).<br/>"
        f"<b>Pénalités de retard :</b> 3 fois le taux légal + 40 € d'indemnité forfaitaire pour frais de recouvrement (Art. L. 441-10 du Code de Commerce). Pas d'escompte pour paiement anticipé.<br/>"
        f"<b>Réserve de propriété :</b> Les matériaux et fournitures restent la propriété de l'entreprise jusqu'au paiement intégral du prix convenu (Loi n° 80-335).<br/>"
        f"<b>Médiation de la consommation :</b> En cas de litige, recours au médiateur de la consommation agréé (Art. L. 612-1 du Code de la Consommation)."
    )

    if is_invoice:
        right_box_content = (
            "<font color='#0f2a4a'><b>MODALITÉS DE RÈGLEMENT :</b></font><br/>"
            f"<b>Mode de règlement :</b> Virement bancaire<br/>"
            f"<b>Banque :</b> {bank_name}<br/>"
            f"<b>IBAN :</b> <font face='Helvetica-Bold'>{iban}</font><br/>"
            f"<b>BIC :</b> {bic}<br/>"
            f"<b>Titulaire :</b> {company_name}<br/>"
            f"<font color='#475569' size=6.5>Indiquer impérativement la référence <b>{doc_number}</b> dans le libellé du virement.</font>"
        )
        p_right = Paragraph(right_box_content, styles["BankBoxText"])
    else:
        sig_status = quote.get("status")
        if sig_status in ("signed", "accepted", "invoiced"):
            right_box_content = (
                "<font color='#059669'><b>✔ DEVIS ACCEPTÉ ET SIGNÉ ÉLECTRONIQUEMENT</b></font><br/>"
                f"<b>Signataire :</b> {quote.get('signer_name') or client_name}<br/>"
                f"<b>Horodatage eIDAS :</b> {quote.get('signed_at') or doc_date}<br/>"
                "<font color='#475569' size=6.5>Certificat cryptographique SHA-256 archivé.</font>"
            )
        else:
            right_box_content = (
                "<b>BON POUR ACCORD ET COMMANDE :</b><br/>"
                "<font size=7 color='#475569'>Date et signature précédées de la mention manuscrite obligatoire <i>'Bon pour accord et exécution des travaux'</i> :</font><br/><br/><br/><br/>"
                f"<font size=7>Fait à ....................................., le ......./......./{datetime.now().year}</font>"
            )
        p_right = Paragraph(right_box_content, styles["SignBoxText"])

    p_legal = Paragraph(legal_text, styles["LegalSmall"])
    t_footer = Table([[p_legal, p_right]], colWidths=[10.8 * cm, 7.8 * cm])
    t_footer.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOX', (1,0), (1,0), 1, BORDER_COLOR),
        ('BACKGROUND', (1,0), (1,0), BG_LIGHT),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
        ('LEFTPADDING', (1,0), (1,0), 7),
        ('RIGHTPADDING', (1,0), (1,0), 7),
    ]))
    story.append(KeepTogether([t_footer]))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

def generate_invoice_pdf(invoice: dict, settings: dict = None, client: dict = None) -> bytes:
    inv_copy = dict(invoice)
    if not inv_copy.get("quote_number"):
        inv_copy["quote_number"] = invoice.get("number") or invoice.get("invoice_number") or "FAC-2026-001"
    return generate_quote_pdf(inv_copy, settings, client)

def generate_cerfa_vat_pdf(invoice: dict, settings: dict = None, client: dict = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, margin=1.5*cm)
    styles = _get_base_styles()
    story = [
        Paragraph("ATTESTATION SIMPLIFIÉE DE TVA (CERFA N° 13948*05)", styles["DocTitle"]),
        Spacer(1, 0.5*cm),
        Paragraph("Article 279-0 bis du Code Général des Impôts - Locaux d'habitation achevés depuis plus de 2 ans.", styles["CompanyDetails"]),
        Spacer(1, 1*cm),
        Paragraph(f"Client : {invoice.get('client_name', 'Client')}", styles["ClientHeader"]),
        Paragraph(f"Facture N° : {invoice.get('number', invoice.get('invoice_number', 'FAC-2026-001'))}", styles["ClientDetails"]),
        Spacer(1, 1*cm),
        Paragraph("Je certifie que les locaux faisant l'objet des travaux répondent aux conditions de la TVA réduite.", styles["ClientDetails"]),
        Spacer(1, 2*cm),
        Paragraph("Fait à ....................................., le .....................................", styles["ClientDetails"]),
        Paragraph("Signature du client :", styles["ClientHeader"]),
    ]
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

def generate_intervention_pdf(intervention: dict, settings: dict = None, client: dict = None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, margin=1.5*cm)
    styles = _get_base_styles()
    story = [
        Paragraph("RAPPORT D'INTERVENTION CHANTIER", styles["DocTitle"]),
        Spacer(1, 0.5*cm),
        Paragraph(f"<b>Client :</b> {intervention.get('client_name', '')}", styles["ClientDetails"]),
        Paragraph(f"<b>Adresse :</b> {intervention.get('address', '')}", styles["ClientDetails"]),
        Paragraph(f"<b>Date :</b> {intervention.get('scheduled_date', '')} {intervention.get('scheduled_time', '')}", styles["ClientDetails"]),
        Spacer(1, 0.5*cm),
        Paragraph(f"<b>Intervention :</b> {intervention.get('title', '')}", styles["ClientHeader"]),
        Paragraph(f"<b>Notes :</b> {intervention.get('notes', 'Aucune note')}", styles["ClientDetails"]),
        Spacer(1, 2*cm),
        Paragraph("Signature du technicien :", styles["ClientHeader"]),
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

    def generate_intervention(self, intervention: dict, settings: dict = None, client: dict = None) -> bytes:
        return generate_intervention_pdf(intervention, settings, client)

    def generate_intervention_pdf(self, intervention: dict, settings: dict = None, client: dict = None) -> bytes:
        return generate_intervention_pdf(intervention, settings, client)
