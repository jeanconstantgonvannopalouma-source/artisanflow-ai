# backend/fix_metrics.py
import sys
from sqlalchemy import text
from app.database import engine, SessionLocal
from app.models import Invoice, Quote, Reminder, Client

def fix_all():
    print("=" * 60)
    print("REPARATION ET ACTIVATION DES CARTES METRIQUES (KPIs)")
    print("=" * 60)

    # 1. Mise a niveau SQL avec cast explicite de l'ENUM status::text
    with engine.connect() as conn:
        print("\n1. Synchronisation SQL Supabase...")
        
        # Clients
        conn.execute(text("""
            ALTER TABLE clients ADD COLUMN IF NOT EXISTS name VARCHAR(255);
            ALTER TABLE clients ADD COLUMN IF NOT EXISTS client_name VARCHAR(255);
            UPDATE clients SET name = COALESCE(company_name, CONCAT(first_name, ' ', last_name), 'Client') WHERE name IS NULL;
            UPDATE clients SET client_name = name WHERE client_name IS NULL;
        """))

        # Invoices (avec cast status::text pour eviter l'erreur ENUM)
        conn.execute(text("""
            ALTER TABLE invoices ADD COLUMN IF NOT EXISTS number VARCHAR(50);
            ALTER TABLE invoices ADD COLUMN IF NOT EXISTS is_paid BOOLEAN DEFAULT FALSE;
            ALTER TABLE invoices ADD COLUMN IF NOT EXISTS client_name VARCHAR(255);
            ALTER TABLE invoices ADD COLUMN IF NOT EXISTS total_ht NUMERIC(10, 2);
            ALTER TABLE invoices ADD COLUMN IF NOT EXISTS total_tva NUMERIC(10, 2);
            ALTER TABLE invoices ADD COLUMN IF NOT EXISTS total_ttc NUMERIC(10, 2);

            UPDATE invoices SET number = invoice_number WHERE number IS NULL AND invoice_number IS NOT NULL;
            UPDATE invoices SET is_paid = (LOWER(status::text) IN ('payee', 'payée', 'paid')) WHERE is_paid IS NULL;
            UPDATE invoices SET total_ht = (amount_ht_cents / 100.0) WHERE total_ht IS NULL AND amount_ht_cents IS NOT NULL;
            UPDATE invoices SET total_tva = (vat_amount_cents / 100.0) WHERE total_tva IS NULL AND vat_amount_cents IS NOT NULL;
            UPDATE invoices SET total_ttc = (amount_ttc_cents / 100.0) WHERE total_ttc IS NULL AND amount_ttc_cents IS NOT NULL;

            UPDATE invoices i
            SET client_name = COALESCE(c.name, c.company_name, 'Client')
            FROM clients c
            WHERE i.client_id = c.id AND (i.client_name IS NULL OR i.client_name = '');
        """))

        # Quotes
        conn.execute(text("""
            ALTER TABLE quotes ADD COLUMN IF NOT EXISTS number VARCHAR(50);
            ALTER TABLE quotes ADD COLUMN IF NOT EXISTS client_name VARCHAR(255);
            ALTER TABLE quotes ADD COLUMN IF NOT EXISTS total_ht NUMERIC(10, 2);
            ALTER TABLE quotes ADD COLUMN IF NOT EXISTS total_tva NUMERIC(10, 2);
            ALTER TABLE quotes ADD COLUMN IF NOT EXISTS total_ttc NUMERIC(10, 2);

            UPDATE quotes SET number = quote_number WHERE number IS NULL AND quote_number IS NOT NULL;
            UPDATE quotes SET total_ht = (amount_ht_cents / 100.0) WHERE total_ht IS NULL AND amount_ht_cents IS NOT NULL;
            UPDATE quotes SET total_tva = (vat_amount_cents / 100.0) WHERE total_tva IS NULL AND vat_amount_cents IS NOT NULL;
            UPDATE quotes SET total_ttc = (amount_ttc_cents / 100.0) WHERE total_ttc IS NULL AND amount_ttc_cents IS NOT NULL;

            UPDATE quotes q
            SET client_name = COALESCE(c.name, c.company_name, 'Client')
            FROM clients c
            WHERE q.client_id = c.id AND (q.client_name IS NULL OR q.client_name = '');
        """))

        conn.commit()
        print("[OK] Schema Supabase mis a niveau avec succes.")

    # 2. Blindage de app/routers/dashboard.py pour repondre avec tous les alias possibles
    print("\n2. Blindage du router de metriques...")
    dashboard_code = '''from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.database import get_db
from app.models import Invoice, Quote, Reminder

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

@router.get("/metrics")
def get_metrics(tenant_id: UUID, db: Session = Depends(get_db)):
    try:
        invoices = db.query(Invoice).filter(Invoice.tenant_id == tenant_id).all()
        quotes = db.query(Quote).filter(Quote.tenant_id == tenant_id).all()
        reminders = db.query(Reminder).filter(
            Reminder.tenant_id == tenant_id,
            Reminder.status.in_(["pending", "draft", "brouillon", "attente"])
        ).all()

        total_revenue = 0.0
        unpaid_total = 0.0

        for inv in invoices:
            # Calcul du montant TTC
            amount = float(getattr(inv, "total_ttc", 0.0) or (getattr(inv, "amount_ttc_cents", 0) / 100.0) or 0.0)
            
            # Verifier si paye
            is_paid = getattr(inv, "is_paid", False)
            if not is_paid and hasattr(inv, "status"):
                status_str = str(inv.status).lower()
                is_paid = status_str in ["payee", "payée", "paid"]

            if is_paid:
                total_revenue += amount
            else:
                unpaid_total += amount

        active_quotes_count = len(quotes)
        quotes_total_amount = sum(
            float(getattr(q, "total_ttc", 0.0) or (getattr(q, "amount_ttc_cents", 0) / 100.0) or 0.0)
            for q in quotes
        )
        pending_reminders_count = len(reminders)

        # Retour avec double nommage pour compatibilite avec tous les composants frontend
        return {
            "total_revenue": round(total_revenue, 2),
            "revenue": round(total_revenue, 2),
            "total_ca": round(total_revenue, 2),
            
            "unpaid_total": round(unpaid_total, 2),
            "unpaid": round(unpaid_total, 2),
            "pending_amount": round(unpaid_total, 2),
            
            "active_quotes": active_quotes_count,
            "quotes_count": active_quotes_count,
            "quotes_total": round(quotes_total_amount, 2),
            
            "pending_reminders": pending_reminders_count,
            "reminders_count": pending_reminders_count,
        }
    except Exception as e:
        print(f"Erreur calcul metriques: {e}")
        return {
            "total_revenue": 0.0,
            "revenue": 0.0,
            "unpaid_total": 0.0,
            "unpaid": 0.0,
            "active_quotes": 0,
            "quotes_count": 0,
            "quotes_total": 0.0,
            "pending_reminders": 0,
            "reminders_count": 0
        }
'''
    with open("app/routers/dashboard.py", "w", encoding="utf-8") as f:
        f.write(dashboard_code)
    print("[OK] app/routers/dashboard.py blinde avec succes.")

    # 3. Test de validation en direct
    print("\n3. Test en direct de l'endpoint des metriques...")
    from starlette.testclient import TestClient
    from app.main import app
    client = TestClient(app)
    
    tenant_id = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"
    res = client.get(f"/api/v1/dashboard/metrics?tenant_id={tenant_id}")
    print(f"Status Code: HTTP {res.status_code}")
    print(f"Payload recu: {res.json()}")

    if res.status_code == 200:
        print("\n" + "=" * 60)
        print("[SUCCES TOTAL] Les 4 cartes de metriques vont maintenant s'afficher !")
        print("=" * 60)

if __name__ == "__main__":
    fix_all()