import uuid
import logging
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import UUID4
from app.core.database import get_db
from app.models import Invoice, Quote, Reminder, Document, QualityCheck, QualityResult, ReminderStatus

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/metrics", summary="Métriques financières et opérationnelles")
def get_dashboard_metrics(
    tenant_id: str = Depends(get_current_tenant_id),
    db: Session = Depends(get_db)
):
    try:
        # 1. Chiffre d'Affaires total facturé
        total_invoiced = db.query(func.coalesce(func.sum(Invoice.amount_ttc_cents), 0)).filter(
            Invoice.tenant_id == tenant_id
        ).scalar() or 0

        # 2. Total encaissé
        total_paid = db.query(func.coalesce(func.sum(Invoice.amount_paid_cents), 0)).filter(
            Invoice.tenant_id == tenant_id
        ).scalar() or 0

        # 3. Total dû
        total_due = db.query(func.coalesce(func.sum(Invoice.amount_due_cents), 0)).filter(
            Invoice.tenant_id == tenant_id
        ).scalar() or 0

        # 4. Devis
        quotes_count = db.query(func.count(Quote.id)).filter(Quote.tenant_id == tenant_id).scalar() or 0

        # 5. Relances en attente
        pending_reminders = db.query(func.count(Reminder.id)).filter(
            Reminder.tenant_id == tenant_id,
            Reminder.status == ReminderStatus.brouillon
        ).scalar() or 0

        # 6. Alertes qualité
        quality_alerts = db.query(func.count(QualityCheck.id)).filter(
            QualityCheck.tenant_id == tenant_id,
            QualityCheck.result == QualityResult.flagged
        ).scalar() or 0

        # 7. Total documents
        documents_count = db.query(func.count(Document.id)).filter(Document.tenant_id == tenant_id).scalar() or 0

        return {
            "financials": {
                "total_invoiced_ttc": float(total_invoiced) / 100.0,
                "total_paid_ttc": float(total_paid) / 100.0,
                "total_due_ttc": float(total_due) / 100.0,
            },
            "operational": {
                "total_documents_processed": int(documents_count),
                "total_quotes": int(quotes_count),
                "pending_reminders_to_approve": int(pending_reminders),
                "quality_alerts": int(quality_alerts)
            }
        }
    except Exception as e:
        logger.exception("Erreur lors du calcul des métriques dashboard")
        return {
            "financials": {"total_invoiced_ttc": 0.0, "total_paid_ttc": 0.0, "total_due_ttc": 0.0},
            "operational": {"total_documents_processed": 0, "total_quotes": 0, "pending_reminders_to_approve": 0, "quality_alerts": 0},
            "error": str(e)
        }
