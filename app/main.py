"""
ERP / POS AI Middleware — Main Entry Point
All routers are registered here. To add a new feature:
  1. Create folder inside app/pos/ or app/erp/
  2. Add __init__.py + routes.py
  3. Import router in app/pos/router.py or app/erp/router.py
  That's it — no changes needed in this file!

API versioning:
  Every router is registered twice — once under /api/v1/... for new
  clients, and once unprefixed for existing local integrations (e.g.
  the bundled ASP.NET AIService.cs and any in-progress demos). Both
  sets of routes share the same auth, the same sample/MSSQL database,
  and the same handlers — there is no behavioral difference, only the
  URL prefix.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.middleware import SlowAPIMiddleware

from app.config import settings
from app.erp.router import erp_router
from app.health.routes import router as health_router
from app.observability import RequestContextMiddleware, setup_metrics
from app.ollama_client import close_ollama_client
from app.pos.router import pos_router
from app.rate_limit import limiter
from app.shared.error_handlers import register_exception_handlers


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    yield
    await close_ollama_client()


app = FastAPI(
    title="ERP / POS AI Middleware",
    description="Local AI-powered suggestions for ERP and POS. Runs 100% on-premise via Ollama.",  # noqa: E501
    version="2.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Attach rate-limiter state so slowapi can find it
app.state.limiter = limiter
register_exception_handlers(app)

# Allow ASP.NET apps to call this API.
# Set CORS_ORIGINS in .env as a comma-separated list (e.g. http://localhost:5000,https://erp.mycompany.local)
# Falls back to "*" only when APP_DEBUG=True for local development.
allow_origins = settings.allowed_cors_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials="*" not in allow_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
# Rate limiting — must come after CORSMiddleware
app.add_middleware(SlowAPIMiddleware)

# Adds X-Request-ID to every response, logs each request, and records
# Prometheus metrics (method/path/status/duration) when available.
app.add_middleware(RequestContextMiddleware)


# ── Register all routers ──────────────────────────────────────
API_V1_PREFIX = f"/api/{settings.api_version}"

# Versioned routes — recommended for new integrations
app.include_router(health_router, prefix=API_V1_PREFIX)
app.include_router(pos_router, prefix=API_V1_PREFIX)
app.include_router(erp_router, prefix=API_V1_PREFIX)

# Unversioned routes — kept for backward compatibility with existing
# local demos and the bundled aspnet-integration/AIService.cs
app.include_router(health_router)
app.include_router(pos_router)
app.include_router(erp_router)

# Prometheus metrics, available at both /metrics and /api/v1/metrics
setup_metrics(app, paths=("/metrics", f"{API_V1_PREFIX}/metrics"))


# ── Root endpoint ─────────────────────────────────────────────
@app.get("/", tags=["Root"])
def root():
    return {
        "app": "ERP/POS AI Middleware",
        "version": "2.1.0",
        "api_version": settings.api_version,
        "status": "running",
        "model": settings.ollama_model,
        "docs": "/docs",
        "metrics": "/metrics",
        "endpoints": {
            "pos": [
                f"POST {API_V1_PREFIX}/pos/product-suggestions/suggest",
                f"POST {API_V1_PREFIX}/pos/autofill/fill",
                f"GET  {API_V1_PREFIX}/pos/billing-history/{{customer_id}}",
                f"POST {API_V1_PREFIX}/pos/billing-history/summarise",
                f"POST {API_V1_PREFIX}/pos/customer-insights/profile",
                f"POST {API_V1_PREFIX}/pos/customer-insights/segment-analysis",
            ],
            "erp": [
                f"POST {API_V1_PREFIX}/erp/inventory/suggest-reorder",
                f"GET  {API_V1_PREFIX}/erp/inventory/low-stock",
                f"POST {API_V1_PREFIX}/erp/invoice/generate",
                f"POST {API_V1_PREFIX}/erp/invoice/suggest-terms",
                f"POST {API_V1_PREFIX}/erp/sales-forecast/predict",
                f"GET  {API_V1_PREFIX}/erp/sales-forecast/trends",
                f"GET  {API_V1_PREFIX}/erp/purchase-orders/",
                f"POST {API_V1_PREFIX}/erp/purchase-orders/suggest",
                f"POST {API_V1_PREFIX}/erp/chatbot/chat",
            ],
        },
        "note": (
            "Unversioned routes (e.g. /erp/inventory/low-stock) are also "
            "registered for backward compatibility with existing integrations."
        ),
    }


# ── Run directly ──────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.debug,
    )
