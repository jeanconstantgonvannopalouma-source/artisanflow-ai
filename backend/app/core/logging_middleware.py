import time
import logging
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("artisanflow.request")

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        start_time = time.monotonic()
        response = await call_next(request)
        duration = time.monotonic() - start_time
        logger.info(
            f"{request.method} {request.url.path} - "
            f"Status: {response.status_code} - "
            f"Time: {duration:.3f}s"
        )
        return response
