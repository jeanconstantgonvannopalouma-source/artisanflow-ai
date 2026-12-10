import os
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware

# 1. Initialisation de l'application FastAPI
app = FastAPI(
    title="ArtisanFlow AI API",
    description="SaaS ERP & Fintech BTP : Devis IA, Facturation Acompte/Solde, Recouvrement L.441-10",
    version="1.0.0"
)

# 2. Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Router principal API v1
api_v1 = APIRouter(prefix="/api/v1")

# 4. Chargement dynamique et sécurisé de tous les routeurs
router_modules = [
    "quotes",
    "invoices",
    "payments",
    "emails",
    "reminders",
    "closing",
    "dashboard",
    "accounting",
    "catalog",
    "profitability",
    "clients",
    "audio"
]

for mod_name in router_modules:
    try:
        mod = __import__(f"app.routers.{mod_name}", fromlist=["router"])
        if hasattr(mod, "router"):
            # Enregistrement sous /api/v1/... (pour le Frontend Next.js)
            api_v1.include_router(mod.router)
            # Enregistrement à la racine (pour compatibilité directe)
            app.include_router(mod.router)
            print(f"✅ Routeur chargé : {mod_name}")
    except Exception as e:
        print(f"⚠️ Routeur '{mod_name}' non chargé : {e}")

# Inclusion du router v1 dans l'application FastAPI
app.include_router(api_v1)


@app.get("/")
def read_root():
    return {
        "app": "ArtisanFlow AI API",
        "status": "online",
        "docs_url": "/docs",
        "api_v1_prefix": "/api/v1"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}