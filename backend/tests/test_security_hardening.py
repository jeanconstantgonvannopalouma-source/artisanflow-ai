import pytest
import os
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.core.middleware import RateLimitMiddleware
from app.routers import payments as payments_module

def test_cors_origins():
    os.environ["ALLOWED_ORIGINS"] = "https://app.artisanflow.ai,https://test.artisanflow.ai"
    from app.main import get_allowed_origins
    origins = get_allowed_origins()
    assert "https://app.artisanflow.ai" in origins
    assert "https://test.artisanflow.ai" in origins
    assert len(origins) == 2

def test_rate_limit_middleware():
    app = FastAPI()
    app.add_middleware(RateLimitMiddleware, default_max=100, strict_max=2, strict_paths=("/test",))

    @app.get("/test")
    async def test_route():
        return {"ok": True}

    client = TestClient(app)
    assert client.get("/test").status_code == 200
    assert client.get("/test").status_code == 200
    assert client.get("/test").status_code == 429

def test_webhook_production_fails_without_secret(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setattr(payments_module, "STRIPE_WEBHOOK_SECRET", "")

    app = FastAPI()
    app.include_router(payments_module.router, prefix="/api/v1")
    client = TestClient(app)

    response = client.post("/api/v1/payments/webhook")
    assert response.status_code == 500
