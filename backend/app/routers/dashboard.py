from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Invoice, Quote, Reminder
from app.core.auth import get_current_tenant_id

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

@router.get("/metrics")
def get_metrics(
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    try:
        invoices = db.query(Invoice).filter(Invoice.tenant_id == tenant_id).all()
        quotes = db.query(Quote).filter(Quote.tenant_id == tenant_id).all()
        all_reminders = db.query(Reminder).filter(Reminder.tenant_id == tenant_id).all()

        pending_reminders = [
            r for r in all_reminders
            if str(getattr(r, "status", "")).lower() in ["draft", "prepared", "pending", "brouillon", "attente"]
            or getattr(r, "sent_at", None) is None
        ]

        total_revenue_ht = 0.0
        total_revenue_ttc = 0.0
        unpaid_total = 0.0

        for inv in invoices:
            amount_ttc = float(getattr(inv, "total_ttc", 0.0) or (getattr(inv, "amount_ttc_cents", 0) / 100.0) or 0.0)
            amount_ht = float(getattr(inv, "total_ht", 0.0) or (getattr(inv, "amount_ht_cents", 0) / 100.0) or 0.0)
            
            is_paid = getattr(inv, "is_paid", False)
            if not is_paid and hasattr(inv, "status"):
                status_str = str(inv.status).lower()
                is_paid = status_str in ["payee", "payée", "paid", "encaissée", "encaissee"]

            if is_paid:
                total_revenue_ttc += amount_ttc
                total_revenue_ht += amount_ht
            else:
                unpaid_total += amount_ttc

        # Devis en cours : uniquement les devis en attente de signature
        pending_quotes = [
            q for q in quotes
            if str(getattr(q, "status", "")).lower() in ["draft", "pending", "sent", "attente", "en attente"]
        ]
        
        pending_quotes_count = len(pending_quotes)
        pending_quotes_total = sum(
            float(getattr(q, "total_ttc", 0.0) or (getattr(q, "amount_ttc_cents", 0) / 100.0) or 0.0)
            for q in pending_quotes
        )
        
        pending_reminders_count = len(pending_reminders)

        return {
            "total_revenue": round(total_revenue_ttc, 2),
            "revenue": round(total_revenue_ttc, 2),
            "total_ca_ht": round(total_revenue_ht, 2),
            "total_ca": round(total_revenue_ttc, 2),
            "unpaid_total": round(unpaid_total, 2),
            "unpaid": round(unpaid_total, 2),
            "pending_amount": round(unpaid_total, 2),
            "active_quotes": pending_quotes_count,
            "quotes_count": pending_quotes_count,
            "quotes_total": round(pending_quotes_total, 2),
            "total_quotes_count": len(quotes),
            "pending_reminders": pending_reminders_count,
            "reminders_count": pending_reminders_count,
        }
    except Exception as e:
        print(f"Erreur métriques: {e}")
        return {
            "total_revenue": 0.0,
            "revenue": 0.0,
            "total_ca_ht": 0.0,
            "unpaid_total": 0.0,
            "unpaid": 0.0,
            "active_quotes": 0,
            "quotes_count": 0,
            "quotes_total": 0.0,
            "pending_reminders": 0,
            "reminders_count": 0
        }
