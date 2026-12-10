import os

file_path = os.path.join("app", "services", "pdf_generator.py")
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

    def generate_invoice_pdf(self, invoice_data: dict, items: list = None, is_quote: bool = False) -> bytes:
        if items is None:
            items = [{"description": "Prestation de plomberie / sanitaire", "quantity": 1, "unit_price_ht": float(invoice_data.get('total_ht', 0) or 0), "total_ht": float(invoice_data.get('total_ht', 0) or 0)}]
            
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
        elements = []

        title = "DEVIS" if is_quote else "FACTURE"
        num = invoice_data.get('number') or invoice_data.get('invoice_number') or invoice_data.get('quote_number') or "FAC-2025"
        
        elements.append(Paragraph(f"<b>{title} N° {num}</b>", self.styles['Title']))
        elements.append(Spacer(1, 1*cm))

        client_name = invoice_data.get('client_name') or "Client"
        client_addr = invoice_data.get('client_address') or invoice_data.get('address') or "Adresse non renseignee"

        data = [
            [Paragraph("<b>ÉMETTEUR</b>", self.custom_style), Paragraph("<b>CLIENT</b>", self.custom_style)],
            [
                Paragraph("<b>MARC PLOMBERIE SARL</b><br/>123 Rue de la Paix<br/>75001 Paris<br/>SIRET: 123 456 789 00012<br/>Assurance Decennale SMABTP", self.custom_style),
                Paragraph(f"<b>{client_name}</b><br/>{client_addr}", self.custom_style)
            ]
        ]
        elements.append(Table(data, colWidths=[9*cm, 8*cm]))
        elements.append(Spacer(1, 1*cm))

        table_data = [["Description", "Qte", "P.U. HT", "Total HT"]]
        for item in items:
            table_data.append([
                str(item.get('description', 'Prestation')),
                str(item.get('quantity', 1)),
                f"{float(item.get('unit_price_ht', 0) or 0):.2f} €",
                f"{float(item.get('total_ht', 0) or 0):.2f} €"
            ])

        t = Table(table_data, colWidths=[9*cm, 2*cm, 3*cm, 3*cm])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ]))
        elements.append(t)
        elements.append(Spacer(1, 1*cm))

        total_ht = float(invoice_data.get('total_ht', 0) or 0)
        total_ttc = float(invoice_data.get('total_ttc', 0) or 0)
        total_tva = float(invoice_data.get('total_tva', 0) or (total_ttc - total_ht))

        tot_data = [
            ["", "TOTAL HT", f"{total_ht:.2f} €"],
            ["", "TVA (20%)", f"{total_tva:.2f} €"],
            ["", "TOTAL TTC", f"{total_ttc:.2f} €"]
        ]
        elements.append(Table(tot_data, colWidths=[10*cm, 4*cm, 3*cm]))
        elements.append(Spacer(1, 1.5*cm))

        legal = \"\"\"
        <b>Garantie Decennale :</b> Contrat SMABTP n° 123456789.<br/>
        <b>Conditions :</b> Reglement a 30 jours. Indemnite forfaitaire legale de 40€ pour frais de recouvrement (Art. L.441-6 du Code de commerce).
        \"\"\"
        if is_quote:
            legal += "<br/><br/><b>Bon pour accord avant execution des travaux. Signature du client :</b>"

        elements.append(Paragraph(legal, self.custom_style))
        doc.build(elements)
        return buffer.getvalue()

def generate_french_invoice_pdf(*args, **kwargs) -> bytes:
    gen = PDFGenerator()
    if args:
        inv = args[0]
        inv_dict = inv if isinstance(inv, dict) else (inv.__dict__ if hasattr(inv, '__dict__') else dict(inv))
        items = args[1] if len(args) > 1 and isinstance(args[1], list) else kwargs.get('items', None)
        return gen.generate_invoice_pdf(inv_dict, items, is_quote=kwargs.get('is_quote', False))
    elif 'invoice_data' in kwargs:
        return gen.generate_invoice_pdf(kwargs['invoice_data'], kwargs.get('items', None), is_quote=kwargs.get('is_quote', False))
    elif 'invoice' in kwargs:
        inv = kwargs['invoice']
        inv_dict = inv if isinstance(inv, dict) else (inv.__dict__ if hasattr(inv, '__dict__') else dict(inv))
        return gen.generate_invoice_pdf(inv_dict, kwargs.get('items', None), is_quote=kwargs.get('is_quote', False))
    return gen.generate_invoice_pdf({}, [], False)
"""

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content.strip())

print(f"SUCCES : {file_path} fournit desormais 'PDFGenerator' ET 'generate_french_invoice_pdf'.")
