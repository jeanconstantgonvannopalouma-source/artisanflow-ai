import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from typing import List, Dict, Optional

SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SMTP_FROM = os.getenv("SMTP_FROM", "contact@artisanflow.fr")


def build_email_template(
    title: str,
    recipient_name: str,
    main_message: str,
    action_button_text: Optional[str] = None,
    action_button_url: Optional[str] = None,
    details: Optional[Dict[str, str]] = None,
    company_name: str = "ArtisanFlow BTP"
) -> str:
    """
    Génère un template HTML d'email responsive et professionnel aux standards BTP.
    """
    details_html = ""
    if details:
        rows = "".join([
            f"""<tr>
                <td style="padding: 8px 12px; color: #94a3b8; font-size: 13px; border-bottom: 1px solid #334155;">{k}</td>
                <td style="padding: 8px 12px; color: #f8fafc; font-weight: 600; font-size: 13px; text-align: right; border-bottom: 1px solid #334155;">{v}</td>
            </tr>"""
            for k, v in details.items()
        ])
        details_html = f"""
        <table style="width: 100%; border-collapse: collapse; background-color: #0f172a; border-radius: 8px; margin: 20px 0; overflow: hidden; border: 1px solid #334155;">
            {rows}
        </table>
        """

    button_html = ""
    if action_button_text and action_button_url:
        button_html = f"""
        <div style="text-align: center; margin: 30px 0;">
            <a href="{action_button_url}" style="background-color: #10b981; color: #ffffff; padding: 14px 28px; font-size: 15px; font-weight: bold; text-decoration: none; border-radius: 8px; display: inline-block; box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);">
                {action_button_text} &rarr;
            </a>
        </div>
        """

    return f"""
    <!DOCTYPE html>
    <html lang="fr">
    <head><meta charset="utf-8"></head>
    <body style="margin: 0; padding: 0; background-color: #0b1120; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; color: #e2e8f0;">
        <table style="width: 100%; max-width: 600px; margin: 40px auto; background-color: #1e293b; border-radius: 12px; overflow: hidden; border: 1px solid #334155;">
            <tr>
                <td style="padding: 28px 32px; background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); border-bottom: 1px solid #334155;">
                    <div style="font-size: 20px; font-weight: bold; color: #38bdf8;">
                        ⚡ {company_name}
                    </div>
                </td>
            </tr>
            <tr>
                <td style="padding: 32px;">
                    <h2 style="margin-top: 0; color: #ffffff; font-size: 20px; font-weight: 700;">{title}</h2>
                    <p style="color: #cbd5e1; font-size: 14px; line-height: 1.6;">Bonjour {recipient_name},</p>
                    <p style="color: #94a3b8; font-size: 14px; line-height: 1.6;">{main_message}</p>
                    
                    {details_html}
                    {button_html}

                    <p style="color: #64748b; font-size: 12px; margin-top: 30px; border-top: 1px solid #334155; padding-top: 20px;">
                        Les documents contractuels sont joints au format PDF à ce courriel. Document conforme au Code Civil et aux mentions de garantie décennale Spinetta.
                    </p>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """


def send_email_with_attachments(
    to_email: str,
    subject: str,
    html_content: str,
    attachments: Optional[List[Dict[str, bytes]]] = None,
    from_email: Optional[str] = None
) -> Dict:
    """
    Envoie un email avec pièces jointes PDF (SMTP réel ou Mode Simulation).
    attachments = [{"filename": "devis.pdf", "content": b"..."}]
    """
    sender = from_email or SMTP_FROM

    # 1. Vérification si SMTP est configuré
    if SMTP_HOST and SMTP_USER and SMTP_PASSWORD:
        try:
            msg = MIMEMultipart("mixed")
            msg["Subject"] = subject
            msg["From"] = sender
            msg["To"] = to_email

            alt_part = MIMEMultipart("alternative")
            alt_part.attach(MIMEText(html_content, "html", "utf-8"))
            msg.attach(alt_part)

            if attachments:
                for att in attachments:
                    part = MIMEApplication(att["content"], _subtype="pdf")
                    part.add_header("Content-Disposition", "attachment", filename=att["filename"])
                    msg.attach(part)

            with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=10) as server:
                server.starttls()
                server.login(SMTP_USER, SMTP_PASSWORD)
                server.sendmail(sender, [to_email], msg.as_string())

            return {
                "success": True,
                "mode": "smtp_live",
                "recipient": to_email,
                "message": f"Email envoyé avec succès à {to_email}"
            }
        except Exception as e:
            return {
                "success": False,
                "mode": "smtp_error",
                "error": str(e),
                "recipient": to_email
            }

    # 2. Mode Démo / Simulation (Idéal dev et démos sans bloquer)
    att_names = [a["filename"] for a in (attachments or [])]
    return {
        "success": True,
        "mode": "simulation",
        "recipient": to_email,
        "subject": subject,
        "attachments": att_names,
        "message": f"[SIMULATION] Email préparé pour {to_email} avec {len(att_names)} pièce(s) jointe(s)."
    }
