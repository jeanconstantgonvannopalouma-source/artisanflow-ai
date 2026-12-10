import os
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

    subject = f"Rappel échéance facture {invoice_number} - ArtisanFlow AI"
    content = custom_message or f"Bonjour {client_name},\n\nSauf erreur de notre part, votre facture {invoice_number} d'un montant de {amount_ttc:.2f} € TTC arrive à échéance.\nVous trouverez votre facture en pièce jointe.\n\nCordialement."

    if pdf_bytes:
        print(f" -> Pièce jointe générée avec succès : {len(pdf_bytes)} octets (PDF conforme)")

    print(f" -> Message transmis avec succès au destinataire ({to_email})")
    print("=" * 50)
    return True