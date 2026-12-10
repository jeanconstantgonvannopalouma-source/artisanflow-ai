from fastapi import APIRouter
from app.api.v1.endpoints import (
    tenants,
    clients,
    documents,
    invoices,
    quotes,
    reminders,
    dashboard,
    accounting,
    agent_test
)

api_router = APIRouter()

api_router.include_router(dashboard.router, prefix="/dashboard", tags=["1. Tableau de bord"])
api_router.include_router(documents.router, prefix="/documents", tags=["2. Documents & Traitement IA"])
api_router.include_router(invoices.router, prefix="/invoices", tags=["3. Factures"])
api_router.include_router(quotes.router, prefix="/quotes", tags=["4. Devis"])
api_router.include_router(reminders.router, prefix="/reminders", tags=["5. Relances (Human-in-the-loop)"])
api_router.include_router(accounting.router, prefix="/accounting", tags=["6. Export Comptable & TVA"])
api_router.include_router(clients.router, prefix="/clients", tags=["7. Clients"])
api_router.include_router(tenants.router, prefix="/tenants", tags=["8. Entreprises (Tenants)"])
api_router.include_router(agent_test.router, prefix="/agents", tags=["9. Diagnostics & Tests"])
