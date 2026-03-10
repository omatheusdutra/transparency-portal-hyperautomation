from __future__ import annotations

import logging
from time import perf_counter
from uuid import uuid4

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from transparency_portal.infrastructure.logging import set_correlation_id

logger = logging.getLogger(__name__)


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):  # type: ignore[override]
        correlation_id = request.headers.get("X-Correlation-ID") or str(uuid4())
        request_id = request.headers.get("X-Request-ID") or f"req-{uuid4()}"
        request.state.correlation_id = correlation_id
        request.state.request_id = request_id
        set_correlation_id(correlation_id)

        started = perf_counter()
        response = await call_next(request)
        duration_ms = int((perf_counter() - started) * 1000)

        response.headers["X-Correlation-ID"] = correlation_id
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "HTTP request completed",
            extra={
                "extra": {
                    "path": request.url.path,
                    "method": request.method,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                }
            },
        )
        return response
