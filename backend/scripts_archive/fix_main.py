import os

main_py_code = '''import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
from app.routers import (
    clients,
    documents,
    quotes,
    invoices,
    reminders,
    accounting,
    profitability,
    dashboard,
    interventions,
    catalog
)

# Creation automatique des tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ArtisanFlow AI API",
    version="1.0.0",
    description="OS Administratif et Financier pour Artisans du Bâtiment"
)

# Configuration CORS pour autoriser Next.js
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inclusion des routeurs avec le préfixe /api/v1
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(clients.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(quotes.router, prefix="/api/v1")
app.include_router(invoices.router, prefix="/api/v1")
app.include_router(reminders.router, prefix="/api/v1")
app.include_router(accounting.router, prefix="/api/v1")
app.include_router(profitability.router, prefix="/api/v1")
app.include_router(interventions.router, prefix="/api/v1")
app.include_router(catalog.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {
        "app": "ArtisanFlow AI",
        "status": "online",
        "tenant": "Marc Plomberie SARL",
        "version": "1.0.0"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}
'''

with open(os.path.join("app", "main.py"), "w", encoding="utf-8") as f:
    f.write(main_py_code)

print("app/main.py a ete repare et nettoye avec succes !")
