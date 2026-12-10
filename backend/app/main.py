import os
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware

# 1. Initialisation FastAPI
app = FastAPI(
    title="ArtisanFlow AI API",
    description="SaaS ERP & Fintech BTP : Devis IA, Facturation Acompte/Solde, Recouvrement L.441-10",
    version="1.0.0"
)

# 2. Configuration CORS sécurisée (Dev + Prod)
raw_cors = os.getenv("CORS_ORIGINS", "")
allowed_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "https://artisanflow-ai-six.vercel.app",
]

if raw_cors:
    allowed_origins.extend([origin.strip() for origin in raw_cors.split(",") if origin.strip()])

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins if raw_cors else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Router API v1
api_v1 = APIRouter(prefix="/api/v1")

# 4. Chargement dynamique de tous les modules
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
            api_v1.include_router(mod.router)
            app.include_router(mod.router)
            print(f"✅ Routeur chargé : {mod_name}")
    except Exception as e:
        print(f"⚠️ Routeur '{mod_name}' non chargé : {e}")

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