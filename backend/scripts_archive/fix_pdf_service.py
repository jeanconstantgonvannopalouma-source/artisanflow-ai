import os
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

class PDFGenerator:
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self.custom_style = ParagraphStyle(
            'CustomStyle',
            parent=self.styles['Normal'],
            fontSize=10,
            leading=12
        )

    def generate_invoice_pdf(self, invoice_data: dict, items: list, is_quote: bool = False) -> bytes:
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
        elements = []

        # Titre (Devis ou Facture)
        title = "DEVIS" if is_quote else "FACTURE"
        doc_number = invoice_data.get('number') or invoice_data.get('quote_number') or "SANS NUMERO"
        elements.append(Paragraph(f"<b>{title} N° {doc_number}</b>", self.styles['Title']))
        elements.append(Spacer(1, 1*cm))

        # Infos Entreprise & Client
        data = [
            [Paragraph("<b>ÉMETTEUR</b>", self.custom_style), Paragraph("<b>CLIENT</b>", self.custom_style)],
            [
                Paragraph("MARC PLOMBERIE SARL<br/>123 Rue de la Paix<br/>75001 Paris<br/>SIRET: 123 456 789 00012", self.custom_style),
                Paragraph(f"{invoice_data.get('client_name')}<br/>{invoice_data.get('client_address', 'Adresse non renseignée')}", self.custom_style)
            ]
        ]
        t = Table(data, colWidths=[9*cm, 8*cm])
        elements.append(t)
        elements.append(Spacer(1, 1*cm))

        # Tableau des articles
        table_data = [["Description", "Qté", "Prix U. HT", "Total HT"]]
        for item in items:
            table_data.append([
                item.get('description', ''),
                str(item.get('quantity', 1)),
                f"{item.get('unit_price_ht', 0):.2f} €",
                f"{item.get('total_ht', 0):.2f} €"
            ])

        t_items = Table(table_data, colWidths=[9*cm, 2*cm, 3*cm, 3*cm])
        t_items.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ]))
        elements.append(t_items)
        elements.append(Spacer(1, 1*cm))

        # Totaux
        total_ht = float(invoice_data.get('total_ht', 0))
        total_tva = float(invoice_data.get('total_tva', 0))
        total_ttc = float(invoice_data.get('total_ttc', 0))

        totaux_data = [
            ["", "Total HT", f"{total_ht:.2f} €"],
            ["", "TVA (20%)", f"{total_tva:.2f} €"],
            ["", "TOTAL TTC", f"{total_ttc:.2f} €"]
        ]
        t_total = Table(totaux_data, colWidths=[10*cm, 4*cm, 3*cm])
        t_total.setStyle(TableStyle([
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ]))
        elements.append(t_total)
        
        elements.append(Spacer(1, 2*cm))

        # Mentions Légales Françaises
        legal_text = """
        <b>Assurance Décennale :</b> Contrat SMABTP n° 123456789. <br/>
        <b>Conditions de paiement :</b> Paiement à 30 jours. <br/>
        <b>Pénalités :</b> En cas de retard de paiement, une indemnité forfaitaire de 40€ pour frais de recouvrement sera appliquée (Art. L.441-6).
        """
        if is_quote:
            legal_text += "<br/><br/><b>Bon pour accord avant exécution des travaux. Signature du client :</b>"

        elements.append(Paragraph(legal_text, ParagraphStyle('Legal', parent=self.custom_style, fontSize=8, textColor=colors.grey)))

        doc.build(elements)
        return buffer.getvalue()
