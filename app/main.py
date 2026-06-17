from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.erp.router import erp_router
from app.health.routes import router as health_router
from app.observability import RequestContextMiddleware, configure_logging, setup_metrics
from app.pos.router import pos_router
from app.security import APIKeyMiddleware

configure_logging()

app = FastAPI(
    title="ERP / POS AI Middleware",
    description="Local AI-powered suggestions for ERP and POS via Ollama.",
    version="2.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestContextMiddleware)
app.add_middleware(APIKeyMiddleware)

api_v1_prefix = "/api/v1"

# Versioned API routes for new clients.
app.include_router(health_router, prefix=api_v1_prefix)
app.include_router(pos_router, prefix=api_v1_prefix)
app.include_router(erp_router, prefix=api_v1_prefix)

# Backward-compatible routes for existing local demos.
app.include_router(health_router)
app.include_router(pos_router)
app.include_router(erp_router)
setup_metrics(app)


@app.get("/", tags=["Root"])
def root():
    return {
        "app": "ERP/POS AI Middleware",
        "version": "2.1.0",
        "status": "running",
        "model": settings.ollama_model,
        "docs": "/docs",
        "metrics": "/metrics",
        "api_version": "v1",
        "endpoints": {
            "pos": [
                "POST /api/v1/pos/product-suggestions/suggest",
                "POST /api/v1/pos/autofill/fill",
                "GET  /api/v1/pos/billing-history/{customer_id}",
                "POST /api/v1/pos/billing-history/summarise",
                "POST /api/v1/pos/customer-insights/profile",
                "POST /api/v1/pos/customer-insights/segment-analysis",
            ],
            "erp": [
                "POST /api/v1/erp/inventory/suggest-reorder",
                "GET  /api/v1/erp/inventory/low-stock",
                "POST /api/v1/erp/invoice/generate",
                "POST /api/v1/erp/invoice/suggest-terms",
                "POST /api/v1/erp/sales-forecast/predict",
                "GET  /api/v1/erp/sales-forecast/trends",
                "GET  /api/v1/erp/purchase-orders/",
                "POST /api/v1/erp/purchase-orders/suggest",
                "POST /api/v1/erp/chatbot/chat",
            ],
        },
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.debug,
    )
