import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import (
    documents, quotes, invoices, clients, settings,
    catalog, accounting, dashboard, profitability, reminders, payments,
    interventions, emails
)
from app.core.middleware import RateLimitMiddleware
from app.core.logging_middleware import RequestLoggingMiddleware
from app.core.security_headers import SecurityHeadersMiddleware
from app.core.monitoring import init_sentry

init_sentry()

def get_allowed_origins() -> list[str]:
    return [
        "https://artisanflow-ai.fr",
        "https://www.artisanflow-ai.fr",
        "https://artisanflow-ai-six.vercel.app",
        "https://artisanflow.vercel.app",
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
    ]

app = FastAPI(
    title="ArtisanFlow AI API",
    description="OS Administratif et Financier pour Artisans du Bâtiment",
    version="1.0.0"
)

app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_origins(),
    allow_origin_regex=r"https://.*(artisanflow-ai\.fr|vercel\.app)",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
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
app.include_router(interventions.router, prefix="/api/v1")
app.include_router(emails.router, prefix="/api/v1")

@app.get("/health")
def health():
    return {"status": "ok", "app": "ArtisanFlow AI"}
