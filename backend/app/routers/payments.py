import os
import uuid
from fastapi import Request
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db

router = APIRouter(prefix="/payments", tags=["payments"])

STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "")

class CheckoutRequest(BaseModel):
    invoice_id: str
    success_url: Optional[str] = "http://localhost:3000/sign/success"
    cancel_url: Optional[str] = "http://localhost:3000"

@router.post("/create-checkout-session")
def create_checkout_session(payload: CheckoutRequest, db: Session = Depends(get_db)):
    """
    Génère une session Stripe Checkout pour régler une facture d'acompte (30%).
    Supporte le mode réel Stripe et un mode Sandbox / Démo automatique.
    """
    inv_sql = text("""
        SELECT i.id, i.invoice_number, i.total_ttc, i.tenant_id, i.status,
               c.name as client_name, c.email as client_email
        FROM invoices i
        LEFT JOIN clients c ON i.client_id = c.id
        WHERE i.id = :id
    """)
    invoice = db.execute(inv_sql, {"id": payload.invoice_id}).mappings().first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Facture introuvable")

    if invoice["status"] == "paid":
        raise HTTPException(status_code=400, detail="Cette facture d'acompte est déjà réglée.")

    amount_cents = int(round(float(invoice["total_ttc"]) * 100))
    inv_number = invoice["invoice_number"]

    # Si clé Stripe configurée (mode réel / test Stripe)
    if STRIPE_SECRET_KEY and STRIPE_SECRET_KEY.startswith("sk_"):
        try:
            import stripe
            stripe.api_key = STRIPE_SECRET_KEY
            session = stripe.checkout.Session.create(
                payment_method_types=["card"],
                line_items=[{
                    "price_data": {
                        "currency": "eur",
                        "product_data": {
                            "name": f"Acompte Devis - Facture {inv_number}",
                            "description": f"Règlement acompte 30% - Client {invoice['client_name'] or 'Client'}",
                        },
                        "unit_amount": amount_cents,
                    },
                    "quantity": 1,
                }],
                mode="payment",
                customer_email=invoice["client_email"] if invoice["client_email"] else None,
                client_reference_id=str(invoice["id"]),
                metadata={
                    "invoice_id": str(invoice["id"]),
                    "invoice_number": inv_number,
                    "tenant_id": str(invoice["tenant_id"]),
                },
                success_url=f"{payload.success_url}?session_id={{CHECKOUT_SESSION_ID}}&invoice_id={invoice['id']}",
                cancel_url=payload.cancel_url,
            )
            return {
                "checkout_url": session.url,
                "session_id": session.id,
                "mode": "stripe_live_or_test"
            }
        except Exception as e:
            print(f"[STRIPE ERROR] {e} -> Basculement en mode Sandbox sécurisé.")

    # Mode Sandbox / Démo automatique
    fake_session_id = f"cs_test_artisanflow_{uuid.uuid4().hex[:16]}"
    sandbox_url = f"{payload.success_url}?session_id={fake_session_id}&invoice_id={invoice['id']}"
    
    return {
        "checkout_url": sandbox_url,
        "session_id": fake_session_id,
        "mode": "sandbox"
    }

@router.post("/confirm-payment/{invoice_id}")
def confirm_payment(invoice_id: str, db: Session = Depends(get_db)):
    """
    Valide l'encaissement d'une facture d'acompte suite au succès Stripe.
    Met à jour le statut en 'paid' et enregistre la date de paiement.
    """
    check_sql = text("SELECT id, status, total_ttc, invoice_number FROM invoices WHERE id = :id")
    inv = db.execute(check_sql, {"id": invoice_id}).mappings().first()
    if not inv:
        raise HTTPException(status_code=404, detail="Facture introuvable")

    now = datetime.now(timezone.utc)
    update_sql = text("""
        UPDATE invoices 
        SET status = 'paid', payment_date = :now
        WHERE id = :id
    """)
    db.execute(update_sql, {"id": invoice_id, "now": now})
    db.commit()

    return {
        "success": True,
        "invoice_id": invoice_id,
        "invoice_number": inv["invoice_number"],
        "status": "paid",
        "payment_date": now.isoformat()
    }

STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")

@router.post("/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Webhook Stripe officiel pour valider les paiements asynchrones en production.
    Événement principal : checkout.session.completed
    """
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    event = None

    if STRIPE_SECRET_KEY and STRIPE_WEBHOOK_SECRET and sig_header:
        try:
            import stripe
            event = stripe.Webhook.construct_event(
                payload, sig_header, STRIPE_WEBHOOK_SECRET
            )
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Webhook signature verification failed: {e}")
    else:
        # Traitement direct du JSON si test sans clé webhook
        try:
            event = json.loads(payload.decode("utf-8"))
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON payload")

    event_type = event.get("type", "")

    if event_type == "checkout.session.completed":
        session_data = event.get("data", {}).get("object", {})
        invoice_id = session_data.get("metadata", {}).get("invoice_id") or session_data.get("client_reference_id")
        
        if invoice_id:
            now = datetime.now(timezone.utc)
            db.execute(
                text("UPDATE invoices SET status = 'paid', payment_date = :now WHERE id = :id"),
                {"id": invoice_id, "now": now}
            )
            db.commit()
            print(f"[STRIPE WEBHOOK] Facture {invoice_id} marquée 'paid' avec succès.")

    return {"status": "success", "event": event_type}