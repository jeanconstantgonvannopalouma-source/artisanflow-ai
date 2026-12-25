"""
Middleware de rate limiting et sécurité pour ArtisanFlow AI.
Permet de limiter le nombre de requêtes par IP sur les routes critiques (ex: paiements) et globales.
"""

import os
import time
from collections import defaultdict, deque
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


DEFAULT_MAX = _int_env("RATE_LIMIT_DEFAULT_MAX", 120)
DEFAULT_WINDOW = _int_env("RATE_LIMIT_DEFAULT_WINDOW", 60)
STRICT_MAX = _int_env("RATE_LIMIT_STRICT_MAX", 15)
STRICT_WINDOW = _int_env("RATE_LIMIT_STRICT_WINDOW", 60)

# Chemins soumis à une limite stricte (ex: paiements, auth)
_env_strict = os.getenv("RATE_LIMIT_STRICT_PATHS")
STRICT_PATHS = tuple(
    p.strip() for p in (_env_strict or "/api/v1/payments").split(",") if p.strip()
)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app,
        default_max: int = DEFAULT_MAX,
        default_window: int = DEFAULT_WINDOW,
        strict_max: int = STRICT_MAX,
        strict_window: int = STRICT_WINDOW,
        strict_paths: tuple = STRICT_PATHS,
    ):
        super().__init__(app)
        self.default_max = default_max
        self.default_window = default_window
        self.strict_max = strict_max
        self.strict_window = strict_window
        self.strict_paths = strict_paths
        # Stockage en mémoire des horodatages de requêtes par (client_ip, path)
        self._hits = defaultdict(deque)

    def _limits_for(self, path: str):
        for p in self.strict_paths:
            if path.startswith(p):
                return self.strict_max, self.strict_window
        return self.default_max, self.default_window

    async def dispatch(self, request, call_next):
        path = request.url.path
        # Exclure les healthchecks du rate limiting
        if path in ("/health", "/docs", "/openapi.json", "/redoc"):
            return await call_next(request)

        client = request.client
        client_id = client.host if client else "unknown"
        max_req, window = self._limits_for(path)

        key = (client_id, path)
        now = time.monotonic()
        hits = self._hits[key]

        # Nettoyer les fenêtres expirées
        while hits and now - hits[0] >= window:
            hits.popleft()

        if len(hits) >= max_req:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Trop de requêtes. Veuillez réessayer ultérieurement (Rate Limit Exceeded)."
                },
            )

        hits.append(now)
        return await call_next(request)
