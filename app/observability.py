import logging
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings

logger = logging.getLogger("erp_pos_ai")

try:
    from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
except ImportError:  # pragma: no cover
    CONTENT_TYPE_LATEST = "text/plain"
    Counter = None
    Histogram = None
    generate_latest = None

REQUEST_COUNT = (
    Counter("http_requests_total", "Total HTTP requests", ["method", "path", "status"])
    if Counter
    else None
)
REQUEST_LATENCY = (
    Histogram("http_request_duration_seconds", "HTTP request latency", ["path"])
    if Histogram
    else None
)


def configure_logging() -> None:
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        start = time.perf_counter()
        response = await call_next(request)
        duration_seconds = time.perf_counter() - start
        duration_ms = round(duration_seconds * 1000, 2)

        response.headers["X-Request-ID"] = request_id
        if REQUEST_COUNT is not None:
            REQUEST_COUNT.labels(
                request.method, request.url.path, str(response.status_code)
            ).inc()
        if REQUEST_LATENCY is not None:
            REQUEST_LATENCY.labels(request.url.path).observe(duration_seconds)
        logger.info(
            "request_completed method=%s path=%s status=%s duration_ms=%s request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            request_id,
        )
        return response


def setup_metrics(app: FastAPI) -> None:
    if not settings.metrics_enabled:
        return

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        if generate_latest is None:
            return Response("prometheus_client is not installed", status_code=503)
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
