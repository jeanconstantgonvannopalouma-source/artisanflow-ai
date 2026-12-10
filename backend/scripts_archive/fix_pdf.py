import os
from pathlib import Path

# Chemin du fichier
pdf_service_path = Path("app/services/pdf_generator.py")

pdf_code = """import io
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib import colors
from datetime import datetime

def generate_french_invoice_pdf(document, artisan_info):
    \"\"\"
    Génère un PDF conforme aux normes françaises pour une facture ou un devis.
    document: objet Invoice ou Quote
    artisan_info: dict contenant nom, adresse, siret, iban...
    \"\"\"
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # --- EN-TETE ARTISAN ---
    c.setFont("Helvetica-Bold", 12)
    c.drawString(2*cm, height-2*cm, artisan_info.get("name", "ARTISAN"))
    c.setFont("Helvetica", 9)
    c.drawString(2*cm, height-2.5*cm, artisan_info.get("address", ""))
    c.drawString(2*cm, height-2.9*cm, f"SIRET: {artisan_info.get('siret', '')}")
    c.drawString(2*cm, height-3.3*cm, f"TVA: {artisan_info.get('tva_intra', '')}")

    # --- INFOS DOCUMENT ---
    is_invoice = hasattr(document, 'due_date')
    title = "FACTURE" if is_invoice else "DEVIS"
    doc_nb = getattr(document, 'number', 'SANS-NUMERO')
    
    c.setFont("Helvetica-Bold", 16)
    c.drawRightString(width-2*cm, height-2*cm, title)
    c.setFont("Helvetica", 10)
    c.drawRightString(width-2*cm, height-2.7*cm, f"N° : {doc_nb}")
    c.drawRightString(width-2*cm, height-3.2*cm, f"Date : {datetime.now().strftime('%d/%m/%Y')}")

    # --- CLIENT ---
    c.rect(11*cm, height-6*cm, 8*cm, 2.5*cm)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(11.5*cm, height-4.2*cm, "DESTINATAIRE :")
    c.setFont("Helvetica", 10)
    c.drawString(11.5*cm, height-4.8*cm, getattr(document, 'client_name', 'Client'))

    # --- TABLEAU ARTICLES (SIMPLIFIE) ---
    c.line(2*cm, height-8*cm, width-2*cm, height-8*cm)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(2.5*cm, height-8.5*cm, "Description")
    c.drawRightString(width-3*cm, height-8.5*cm, "Montant HT")
    c.line(2*cm, height-9*cm, width-2*cm, height-9*cm)

    c.setFont("Helvetica", 10)
    c.drawString(2.5*cm, height-10*cm, f"Prestations de travaux selon détail joint / extraction AI")
    c.drawRightString(width-3*cm, height-10*cm, f"{getattr(document, 'total_ht', 0):.2f} €")

    # --- TOTALS ---
    y_totals = height - 15*cm
    c.line(12*cm, y_totals, width-2*cm, y_totals)
    c.drawString(12.5*cm, y_totals-0.6*cm, "Total HT")
    c.drawRightString(width-3*cm, y_totals-0.6*cm, f"{getattr(document, 'total_ht', 0):.2f} €")
    
    c.drawString(12.5*cm, y_totals-1.2*cm, "TVA")
    c.drawRightString(width-3*cm, y_totals-1.2*cm, f"{getattr(document, 'total_tva', 0):.2f} €")

    c.setFont("Helvetica-Bold", 12)
    c.drawString(12.5*cm, y_totals-2*cm, "TOTAL TTC")
    c.drawRightString(width-3*cm, y_totals-2*cm, f"{getattr(document, 'total_ttc', 0):.2f} €")

    # --- MENTIONS LEGALES ---
    c.setFont("Helvetica-Oblique", 8)
    footer_y = 3*cm
    c.drawString(2*cm, footer_y, "Assurance décennale: SMABTP Police n°123456789")
    if is_invoice:
        due = getattr(document, 'due_date', datetime.now())
        if isinstance(due, str): due = datetime.fromisoformat(due)
        c.drawString(2*cm, footer_y-0.4*cm, f"Date limite de paiement : {due.strftime('%d/%m/%Y')}")
        c.drawString(2*cm, footer_y-0.8*cm, "Pénalités de retard : 3 fois le taux d'intérêt légal. Indemnité forfaitaire de 40€.")
    
    c.setFont("Helvetica-Bold", 8)
    c.drawString(2*cm, footer_y-1.5*cm, f"IBAN: {artisan_info.get('iban', '')}")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer
"""

pdf_service_path.write_text(pdf_code, encoding="utf-8")
print("✅ Fichier pdf_generator.py réparé avec la fonction generate_french_invoice_pdf")
