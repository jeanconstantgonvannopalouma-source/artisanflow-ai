# backend/fix_main_routes.py
from pathlib import Path
import re

main_path = Path("app/main.py")
content = main_path.read_text(encoding="utf-8")

# Verifier et creer un main.py propre et complet
main_code = '''from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Importation des routeurs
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

# Configuration CORS pour le frontend Next.js
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Enregistrement standardisé de tous les routeurs sous /api/v1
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

main_path.write_text(main_code, encoding="utf-8")
print("[OK] app/main.py réécrit avec tous les routeurs standardisés sous /api/v1")

# Test immédiat
from starlette.testclient import TestClient
from app.main import app

client = TestClient(app)
tenant_id = "1f6bab05-2753-49da-a452-1c4ee6ea9a88"

print("\n--- TEST DES ROUTES APRES CORRECTION ---")
endpoints = [
    f"/api/v1/dashboard/metrics?tenant_id={tenant_id}",
    f"/api/v1/clients/?tenant_id={tenant_id}",
    f"/api/v1/invoices/?tenant_id={tenant_id}",
    f"/api/v1/quotes/?tenant_id={tenant_id}",
    f"/api/v1/reminders/?tenant_id={tenant_id}",
]

for ep in endpoints:
    res = client.get(ep)
    print(f"{ep:<55} -> HTTP {res.status_code}")
    if "dashboard/metrics" in ep:
        print(f"   Données Métriques : {res.json()}")