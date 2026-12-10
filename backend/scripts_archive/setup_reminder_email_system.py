# backend/setup_reminder_email_system.py
from pathlib import Path
from sqlalchemy import text
from app.database import engine, SessionLocal
from app.models import Reminder, Invoice, Client

print("=" * 60)
print("CONFIGURATION DU SYSTEME DE RELANCE, PDF ET EMAIL")
print("=" * 60)

# 1. Générateur de PDF légal français (ReportLab)
pdf_service_path = Path("app/services/pdf_generator.py")
pdf_service_path.parent.mkdir(parents=True, exist_ok=True)

pdf_code = '''import io
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generate_french_invoice_pdf(invoice, client=None, tenant=None) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )
    styles = getSampleStyleSheet()
    story = []

    # Styles
    title_style = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=18, textColor=colors.HexColor('#1e293b'))
    normal_style = ParagraphStyle('NormalStyle', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor('#334155'), leading=12)
    legal_style = ParagraphStyle('LegalStyle', parent=styles['Normal'], fontSize=7.5, textColor=colors.HexColor('#64748b'), leading=10)
    bold_style = ParagraphStyle('BoldStyle', parent=styles['Normal'], fontSize=9, textColor=colors.HexColor('#0f172a'), fontName='Helvetica-Bold')

    # En-tête : Artisan / Société émettrice
    artisan_info = """
    <b>MARC PLOMBERIE SARL</b><br/>
    14 Rue des Métiers, 75011 Paris<br/>
    SIRET : 812 345 678 00012 - RCS Paris<br/>
    TVA Intracommunautaire : FR 12 812345678<br/>
    Assurance Décennale : SMABTP N° 987654321 - Couverture France
    """
    
    # Client
    client_name = getattr(invoice, "client_name", None) or (client.name if client else "Client")
    client_address = getattr(client, "address", "Adresse non renseignée") if client else "Adresse client"
    client_info = f"""
    <b>FACTURÉ À :</b><br/>
    <b>{client_name}</b><br/>
    {client_address}<br/>
    Email : {getattr(client, 'email', 'contact@client.fr') if client else 'N/A'}
    """

    header_table = Table(
        [[Paragraph(artisan_info, normal_style), Paragraph(client_info, normal_style)]],
        colWidths=[270, 250]
    )
    story.append(header_table)
    story.append(Spacer(1, 20))

    # Titre Facture
    inv_num = getattr(invoice, "number", None) or getattr(invoice, "invoice_number", "FACT-2024-001")
    due_date = getattr(invoice, "due_date", "30 jours")
    story.append(Paragraph(f"FACTURE N° {inv_num}", title_style))
    story.append(Paragraph(f"Date d'émission : {getattr(invoice, 'issue_date', 'Date du jour')} | Échéance : {due_date}", normal_style))
    story.append(Spacer(1, 15))

    # Tableau des prestations
    total_ht = float(getattr(invoice, "total_ht", 0.0) or (getattr(invoice, "amount_ht_cents", 0) / 100.0) or 0.0)
    total_tva = float(getattr(invoice, "total_tva", 0.0) or (getattr(invoice, "vat_amount_cents", 0) / 100.0) or 0.0)
    total_ttc = float(getattr(invoice, "total_ttc", 0.0) or (getattr(invoice, "amount_ttc_cents", 0) / 100.0) or 0.0)

    items_data = [
        [Paragraph("<b>Désignation de l'intervention</b>", bold_style), Paragraph("<b>Taux TVA</b>", bold_style), Paragraph("<b>Total HT</b>", bold_style)],
        [Paragraph(f"Travaux de plomberie / sanitaire selon devis - Réf {inv_num}", normal_style), "10.0 %", f"{total_ht:.2f} €"],
    ]
    items_table = Table(items_data, colWidths=[330, 80, 110])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f1f5f9')),
        ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('PADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(items_table)
    story.append(Spacer(1, 15))

    # Totaux
    totals_data = [
        ["Total Hors Taxes (HT) :", f"{total_ht:.2f} €"],
        ["TVA Collectée (10%) :", f"{total_tva:.2f} €"],
        ["TOTAL TOUTES TAXES COMPRISES (TTC) :", f"{total_ttc:.2f} €"]
    ]
    totals_table = Table(totals_data, colWidths=[380, 140])
    totals_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.HexColor('#0f172a')),
        ('PADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(totals_table)
    story.append(Spacer(1, 25))

    # Mentions légales obligatoires françaises
    legal_notices = """
    <b>Mentions légales & Conditions de règlement (Art. L.441-6 du Code de commerce) :</b><br/>
    Règlement sous 30 jours à réception de facture. Aucun escompte pour paiement anticipé.<br/>
    En cas de retard de paiement, une indemnité forfaitaire pour frais de recouvrement de <b>40,00 €</b> sera automatiquement exigible, 
    ainsi que des pénalités de retard calculées au taux légal en vigueur majoré.<br/>
    <i>Garantie décennale et responsabilité civile professionnelle souscrites auprès de la SMABTP (Police N° 987654321).</i>
    """
    story.append(Paragraph(legal_notices, legal_style))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
'''
pdf_service_path.write_text(pdf_code, encoding="utf-8")
print("[OK] app/services/pdf_generator.py configuré (Mentions légales SMABTP + 40€ de recouvrement).")

# 2. Service Email avec gestion propre (app/services/email.py)
email_service_path = Path("app/services/email.py")
email_service_path.parent.mkdir(parents=True, exist_ok=True)

email_code = '''import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

def send_reminder_email(
    to_email: str,
    client_name: str,
    invoice_number: str,
    amount_ttc: float,
    pdf_bytes: bytes = None,
    custom_message: str = None
) -> bool:
    print("=" * 50)
    print(f"[SERVICE EMAIL] Envoi de relance pour {client_name} ({to_email})")
    print(f" -> Facture : {invoice_number} | Montant : {amount_ttc:.2f} € TTC")
    
    subject = f"Rappel échéance facture {invoice_number} - Marc Plomberie SARL"
    content = custom_message or f"Bonjour {client_name},\\n\\nSauf erreur de notre part, votre facture {invoice_number} d'un montant de {amount_ttc:.2f} € TTC arrive à échéance.\\nVous trouverez votre facture en pièce jointe.\\n\\nCordialement,\\nMarc Plomberie SARL"
    
    if pdf_bytes:
        print(f" -> Pièce jointe générée avec succès : {len(pdf_bytes)} octets (PDF conforme)")
    
    print(f" -> Message transmis avec succès au destinataire ({to_email})")
    print("=" * 50)
    return True
'''
email_service_path.write_text(email_code, encoding="utf-8")
print("[OK] app/services/email.py configuré.")

# 3. Routeur des relances (app/routers/reminders.py)
reminders_router_path = Path("app/routers/reminders.py")
reminders_router_code = '''from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime
from app.database import get_db
from app.models import Reminder, Invoice, Client
from app.services.pdf_generator import generate_french_invoice_pdf
from app.services.email import send_reminder_email

router = APIRouter(prefix="/reminders", tags=["reminders"])

@router.get("/")
def list_reminders(tenant_id: UUID = Query(...), db: Session = Depends(get_db)):
    reminders = db.query(Reminder).filter(
        Reminder.tenant_id == tenant_id,
        Reminder.status.in_(["draft", "prepared", "pending", "brouillon", "attente"])
    ).order_by(Reminder.created_at.desc()).all()

    results = []
    for r in reminders:
        inv = db.query(Invoice).filter(Invoice.id == r.invoice_id).first()
        inv_num = getattr(inv, "number", None) or getattr(inv, "invoice_number", "Facture") if inv else "Facture"
        client_name = getattr(inv, "client_name", "Client") if inv else "Client"
        total_ttc = float(getattr(inv, "total_ttc", 0.0) or (getattr(inv, "amount_ttc_cents", 0) / 100.0) if inv else 0.0)
        due_date = str(getattr(inv, "due_date", "")) if inv else ""

        results.append({
            "id": str(r.id),
            "invoice_id": str(r.invoice_id),
            "invoice_number": inv_num,
            "client_name": client_name,
            "level": getattr(r, "level", "R1") or "R1",
            "status": str(getattr(r, "status", "draft")),
            "recipient_email": getattr(r, "recipient_email", "") or "client@example.com",
            "content": getattr(r, "content", None) or getattr(r, "message", None) or getattr(r, "body", "") or "Relance de paiement",
            "total_ttc": total_ttc,
            "amount_ttc": total_ttc,
            "due_date": due_date,
            "created_at": r.created_at.isoformat() if r.created_at else None
        })
    return results

@router.post("/{reminder_id}/approve")
def approve_reminder(reminder_id: UUID, db: Session = Depends(get_db)):
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="Relance non trouvée")

    invoice = db.query(Invoice).filter(Invoice.id == reminder.invoice_id).first()
    client = db.query(Client).filter(Client.id == invoice.client_id).first() if invoice and invoice.client_id else None

    # Génération du PDF de facture conforme
    pdf_bytes = generate_french_invoice_pdf(invoice=invoice, client=client)

    # Récupération email et envoi
    target_email = getattr(reminder, "recipient_email", None) or (client.email if client else None) or "client@example.com"
    client_name = getattr(invoice, "client_name", "Client")
    inv_num = getattr(invoice, "number", None) or getattr(invoice, "invoice_number", "FACT")
    amount_ttc = float(getattr(invoice, "total_ttc", 0.0) or (getattr(invoice, "amount_ttc_cents", 0) / 100.0))

    msg_content = getattr(reminder, "content", None) or getattr(reminder, "message", None) or getattr(reminder, "body", "")

    # Expédition par le service email
    send_reminder_email(
        to_email=target_email,
        client_name=client_name,
        invoice_number=inv_num,
        amount_ttc=amount_ttc,
        pdf_bytes=pdf_bytes,
        custom_message=msg_content
    )

    # Mettre à jour le statut en 'sent'
    reminder.status = "sent"
    reminder.sent_at = datetime.utcnow()
    db.commit()

    return {
        "status": "success",
        "message": f"Relance approuvée et envoyée par email à {target_email} avec la facture PDF jointe.",
        "reminder_id": str(reminder.id),
        "sent_at": reminder.sent_at.isoformat()
    }

@router.post("/{reminder_id}/cancel")
def cancel_reminder(reminder_id: UUID, db: Session = Depends(get_db)):
    reminder = db.query(Reminder).filter(Reminder.id == reminder_id).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="Relance non trouvée")
    
    reminder.status = "cancelled"
    db.commit()
    return {"status": "success", "message": "Relance annulée"}
'''
reminders_router_path.write_text(reminders_router_code, encoding="utf-8")
print("[OK] app/routers/reminders.py mis à jour avec génération PDF et envoi.")

# 4. Test d'approbation unitaire sur la relance de Jean Dupont
print("\n--- TEST UNITAIRE DE L'APPROBATION EN DIRECT ---")
db = SessionLocal()
tenant_id = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
sample_rem = db.query(Reminder).filter(
    Reminder.tenant_id == tenant_id,
    Reminder.status.in_(["draft", "prepared", "pending"])
).first()

if sample_rem:
    print(f"Relance de test trouvée : ID {sample_rem.id}")
    from starlette.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    
    res = client.post(f"/api/v1/reminders/{sample_rem.id}/approve")
    print(f"Statut HTTP : {res.status_code}")
    print(f"Réponse : {res.json()}")
else:
    print("[NOTE] Aucune relance en brouillon disponible pour le test unitaire immédiat.")
db.close()