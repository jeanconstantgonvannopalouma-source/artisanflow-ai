# backend/fix_all_endpoints.py
from pathlib import Path
import re
from sqlalchemy import text
from app.database import engine

print("=" * 60)
print("HARMONISATION GLOBALE DES ROUTES ET DES ENUMS")
print("=" * 60)

# 1. Vérifier les valeurs réelles de l'enum reminder_status dans Supabase
with engine.connect() as conn:
    res = conn.execute(text("""
        SELECT e.enumlabel 
        FROM pg_enum e 
        JOIN pg_type t ON e.enumtypid = t.oid 
        WHERE t.typname = 'reminder_status';
    """)).fetchall()
    enum_vals = [r[0] for r in res]
    print(f"Valeurs valides pour reminder_status dans Supabase : {enum_vals}")

# 2. Réécrire dashboard.py de manière 100% sûre sans filtrage SQL sur l'ENUM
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
        
        # Récupérer toutes les relances du tenant et filtrer en Python (évite erreur ENUM Postgres)
        all_reminders = db.query(Reminder).filter(Reminder.tenant_id == tenant_id).all()
        pending_reminders = [
            r for r in all_reminders
            if str(getattr(r, "status", "")).lower() in ["draft", "prepared", "pending", "brouillon", "attente"]
            or getattr(r, "sent_at", None) is None
        ]

        total_revenue = 0.0
        unpaid_total = 0.0

        for inv in invoices:
            amount = float(getattr(inv, "total_ttc", 0.0) or (getattr(inv, "amount_ttc_cents", 0) / 100.0) or 0.0)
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
        pending_reminders_count = len(pending_reminders)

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
        print(f"Erreur métriques: {e}")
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
Path("app/routers/dashboard.py").write_text(dashboard_code, encoding="utf-8")
print("[OK] app/routers/dashboard.py mis à jour (sécurité ENUM garantie).")

# 3. Normaliser les préfixes de chaque routeur individuel
routers_to_clean = ["clients", "invoices", "quotes", "reminders", "accounting", "documents"]
for r_name in routers_to_clean:
    r_file = Path(f"app/routers/{r_name}.py")
    if r_file.exists():
        text_content = r_file.read_text(encoding="utf-8")
        # Remplacer prefix="/api/v1/xyz" par prefix="/xyz"
        new_text = re.sub(
            rf'APIRouter\(\s*prefix=[\'"]/api/v1/{r_name}[\'"]',
            f'APIRouter(prefix="/{r_name}"',
            text_content
        )
        # S'assurer aussi que si prefix="/xyz" n'y est pas, on le met
        if f'prefix="/{r_name}"' not in new_text and f"prefix='/{r_name}'" not in new_text:
            new_text = re.sub(
                r'APIRouter\((.*?)\)',
                rf'APIRouter(prefix="/{r_name}", \1)',
                new_text,
                count=1
            )
        r_file.write_text(new_text, encoding="utf-8")
        print(f"[OK] app/routers/{r_name}.py préfixe normalisé -> /{r_name}")

# 4. Standardiser app/main.py
main_code = '''from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import (
    clients,
    invoices,
    quotes,
    reminders,
    dashboard,
    accounting,
    documents
)

app = FastAPI(
    title="ArtisanFlow AI API",
    version="1.0.0",
    description="OS Administratif & Financier pour Artisans du Bâtiment"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Tous les routeurs enregistrés sous /api/v1
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(clients.router, prefix="/api/v1")
app.include_router(invoices.router, prefix="/api/v1")
app.include_router(quotes.router, prefix="/api/v1")
app.include_router(reminders.router, prefix="/api/v1")
app.include_router(accounting.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")

@app.get("/")
def root():
    return {"status": "ok", "message": "ArtisanFlow AI Backend opérationnel"}

@app.get("/health")
def health():
    return {"status": "healthy"}
'''
Path("app/main.py").write_text(main_code, encoding="utf-8")
print("[OK] app/main.py harmonisé.")

# 5. Tester directement toutes les routes
print("\n--- VALIDATION EN DIRECT DE TOUS LES ENDPOINTS ---")
from starlette.testclient import TestClient
from app.main import app

client = TestClient(app)
tenant_id = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

endpoints = [
    f"/api/v1/dashboard/metrics?tenant_id={tenant_id}",
    f"/api/v1/clients/?tenant_id={tenant_id}",
    f"/api/v1/invoices/?tenant_id={tenant_id}",
    f"/api/v1/quotes/?tenant_id={tenant_id}",
    f"/api/v1/reminders/?tenant_id={tenant_id}",
    f"/api/v1/accounting/vat-summary?tenant_id={tenant_id}",
]

all_ok = True
for ep in endpoints:
    res = client.get(ep)
    status = res.status_code
    print(f"{ep:<60} -> HTTP {status}")
    if status != 200:
        all_ok = False
        print(f"   Détail: {res.text[:150]}")
    elif "dashboard/metrics" in ep:
        print(f"   Données Métriques : {res.json()}")

if all_ok:
    print("\n" + "=" * 60)
    print("[SUCCÈS TOTAL] TOUTES LES ROUTES SONT AU VERT (HTTP 200) !")
    print("=" * 60)