"""
ERP / POS AI Middleware — Main Entry Point
All routers are registered here. To add a new feature:
  1. Create folder inside app/pos/ or app/erp/
  2. Add __init__.py + routes.py
  3. Import router in app/pos/router.py or app/erp/router.py
  That's it — no changes needed in this file!
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.pos.router import pos_router
from app.erp.router import erp_router
from app.health.routes import router as health_router
from app.config import settings

app = FastAPI(
    title="ERP / POS AI Middleware",
    description="Local AI-powered suggestions for ERP and POS. Runs 100% on-premise via Ollama.",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Allow ASP.NET apps to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: restrict to server IP in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Register all routers ──────────────────────────────────────
app.include_router(health_router)
app.include_router(pos_router)
app.include_router(erp_router)


# ── Root endpoint ─────────────────────────────────────────────
@app.get("/", tags=["Root"])
def root():
    return {
        "app": "ERP/POS AI Middleware",
        "version": "2.0.0",
        "status": "running",
        "model": settings.ollama_model,
        "docs": "/docs",
        "endpoints": {
            "pos": [
                "POST /pos/product-suggestions/suggest",
                "POST /pos/autofill/fill",
                "GET  /pos/billing-history/{customer_id}",
                "POST /pos/billing-history/summarise",
                "POST /pos/customer-insights/profile",
                "POST /pos/customer-insights/segment-analysis",
            ],
            "erp": [
                "POST /erp/inventory/suggest-reorder",
                "GET  /erp/inventory/low-stock",
                "POST /erp/invoice/generate",
                "POST /erp/invoice/suggest-terms",
                "POST /erp/sales-forecast/predict",
                "GET  /erp/sales-forecast/trends",
                "GET  /erp/purchase-orders/",
                "POST /erp/purchase-orders/suggest",
            ],
        },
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
