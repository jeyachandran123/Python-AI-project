"""
Observability — request IDs, structured request logging, and Prometheus
metrics.

- RequestContextMiddleware: assigns (or propagates) an X-Request-ID for
  every request, logs method/path/status/duration via loguru, and
  records Prometheus counters/histograms when prometheus_client is
  installed.
- setup_metrics: registers a GET /metrics endpoint (and /api/v1/metrics)
  exposing those metrics in Prometheus text format.

prometheus_client is an optional dependency — if it isn't installed,
/metrics returns 503 and metric recording is skipped, so the rest of
the app still works.
"""

from __future__ import annotations

import re
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings
from app.logging_config import logger

try:
    from prometheus_client import (
        CONTENT_TYPE_LATEST,
        Counter,
        Histogram,
        generate_latest,
    )

    _REQUEST_COUNT: Counter | None = Counter(
        "http_requests_total",
        "Total HTTP requests",
        ["method", "path", "status"],
    )
    _REQUEST_LATENCY: Histogram | None = Histogram(
        "http_request_duration_seconds",
        "HTTP request latency in seconds",
        ["method", "path"],
    )
except ImportError:  # pragma: no cover - exercised only without prometheus_client
    CONTENT_TYPE_LATEST = "text/plain"
    generate_latest = None  # type: ignore[assignment]
    _REQUEST_COUNT = None
    _REQUEST_LATENCY = None


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach an X-Request-ID to every request/response and log + measure it.

    - Reuses an inbound X-Request-ID header if the caller (e.g. the
      ASP.NET app) already generated one, so a single request can be
      traced across services.
    - Always sets X-Request-ID on the response.
    - Logs method, path, status, duration, and request_id via loguru.
    - Records Prometheus counters/histograms when available.
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        inbound_request_id = request.headers.get("X-Request-ID", "")
        request_id = (
            inbound_request_id
            if re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", inbound_request_id)
            else str(uuid.uuid4())
        )
        request.state.request_id = request_id
        start = time.perf_counter()

        response = await call_next(request)

        duration_seconds = time.perf_counter() - start
        duration_ms = duration_seconds * 1000

        response.headers["X-Request-ID"] = request_id

        path = request.url.path
        if _REQUEST_COUNT is not None:
            _REQUEST_COUNT.labels(request.method, path, str(response.status_code)).inc()
        if _REQUEST_LATENCY is not None:
            _REQUEST_LATENCY.labels(request.method, path).observe(duration_seconds)

        logger.bind(
            event="http_request",
            request_id=request_id,
            method=request.method,
            path=path,
            status=response.status_code,
            duration_ms=round(duration_ms, 1),
        ).info("HTTP request completed")
        return response


def setup_metrics(app: FastAPI, *, paths: tuple[str, ...] = ("/metrics",)) -> None:
    """Register Prometheus metrics endpoint(s) on `app`.

    No-ops if METRICS_ENABLED=False or prometheus_client isn't installed
    (in which case the route still exists but returns 503, so monitoring
    configs that probe /metrics get a clear signal rather than a 404).
    """
    if not settings.metrics_enabled:
        return

    for path in paths:

        @app.get(path, include_in_schema=False)
        def metrics() -> Response:
            if generate_latest is None:
                return Response("prometheus_client is not installed", status_code=503)
            return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
