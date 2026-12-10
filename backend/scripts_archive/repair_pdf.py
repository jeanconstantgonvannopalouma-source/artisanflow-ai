import os

# Définir le chemin du fichier
file_path = os.path.join("app", "services", "pdf_generator.py")

# S'assurer que le dossier existe
os.makedirs(os.path.dirname(file_path), exist_ok=True)

content = """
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
        num = invoice_data.get('number') or invoice_data.get('quote_number') or "SANS-NUMERO"
        
        elements.append(Paragraph(f"<b>{title} N° {num}</b>", self.styles['Title']))
        elements.append(Spacer(1, 1*cm))

        # Infos Émetteur / Client
        data = [
            [Paragraph("<b>ÉMETTEUR</b>", self.custom_style), Paragraph("<b>CLIENT</b>", self.custom_style)],
            [
                Paragraph("MARC PLOMBERIE SARL<br/>123 Rue de la Paix<br/>75001 Paris<br/>SIRET: 123 456 789", self.custom_style),
                Paragraph(f"{invoice_data.get('client_name', 'Client')}<br/>{invoice_data.get('client_address', '')}", self.custom_style)
            ]
        ]
        elements.append(Table(data, colWidths=[9*cm, 8*cm]))
        elements.append(Spacer(1, 1*cm))

        # Tableau Articles
        table_data = [["Description", "Qté", "P.U. HT", "Total HT"]]
        for item in items:
            table_data.append([
                item.get('description', 'Prestation'),
                str(item.get('quantity', 1)),
                f"{item.get('unit_price_ht', 0):.2f} €",
                f"{item.get('total_ht', 0):.2f} €"
            ])

        t = Table(table_data, colWidths=[9*cm, 2*cm, 3*cm, 3*cm])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ]))
        elements.append(t)
        elements.append(Spacer(1, 1*cm))

        # Totaux
        total_ht = float(invoice_data.get('total_ht', 0))
        total_ttc = float(invoice_data.get('total_ttc', 0))
        
        tot_data = [
            ["", "TOTAL HT", f"{total_ht:.2f} €"],
            ["", "TVA (20%)", f"{(total_ttc - total_ht):.2f} €"],
            ["", "TOTAL TTC", f"{total_ttc:.2f} €"]
        ]
        elements.append(Table(tot_data, colWidths=[10*cm, 4*cm, 3*cm]))
        elements.append(Spacer(1, 2*cm))

        # Mentions Légales
        legal = \"\"\"
        <b>Garantie Décennale :</b> SMABTP Contrat n°123456. <br/>
        <b>Paiement :</b> 30 jours. Indemnité forfaitaire de 40€ pour frais de recouvrement (Art. L.441-6).
        \"\"\"
        if is_quote:
            legal += "<br/><br/><b>Bon pour accord. Signature du client :</b>"
        
        elements.append(Paragraph(legal, self.custom_style))

        doc.build(elements)
        return buffer.getvalue()
"""

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content.strip())

# Créer un __init__.py dans services pour que Python reconnaisse le package
init_path = os.path.join("app", "services", "__init__.py")
if not os.path.exists(init_path):
    with open(init_path, "w") as f:
        pass

print(f"REPARATION TERMINEE : {file_path} a été créé avec la classe PDFGenerator.")
