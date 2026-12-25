import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import documents, quotes, invoices, clients, settings, catalog, accounting, dashboard, profitability, reminders, payments
from app.core.middleware import RateLimitMiddleware
from app.core.logging_middleware import RequestLoggingMiddleware
from app.core.monitoring import init_sentry

init_sentry()

def get_allowed_origins() -> list[str]:
    raw = os.getenv("ALLOWED_ORIGINS")
    if raw:
        return [o.strip() for o in raw.split(",") if o.strip()]
    base = os.getenv("FRONTEND_URL") or os.getenv("APP_URL") or "http://localhost:3000"
    return [base.rstrip("/")]

app = FastAPI(
    title="ArtisanFlow AI API",
    description="OS Administratif et Financier pour Artisans du Bâtiment",
    version="1.0.0"
)

app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router, prefix='/api/v1')
app.include_router(quotes.router, prefix='/api/v1')
app.include_router(invoices.router, prefix='/api/v1')
app.include_router(clients.router, prefix='/api/v1')
app.include_router(settings.router, prefix='/api/v1')
app.include_router(catalog.router, prefix='/api/v1')
app.include_router(accounting.router, prefix='/api/v1')

app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(profitability.router, prefix="/api/v1")
app.include_router(payments.router, prefix="/api/v1")
app.include_router(reminders.router, prefix="/api/v1")

@app.get("/health")
def health():
    return {"status": "ok", "app": "ArtisanFlow AI"}
