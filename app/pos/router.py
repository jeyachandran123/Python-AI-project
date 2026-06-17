"""
POS Master Router — registers all POS feature routers in one place.
To add a new POS feature:
  1. Create a new folder inside app/pos/your_feature/
  2. Add routes.py inside it
  3. Import and include it here
"""

from fastapi import APIRouter, Depends

from app.auth import require_api_key
from app.pos.autofill.routes import router as autofill_router
from app.pos.billing_history.routes import router as billing_history_router
from app.pos.customer_insights.routes import router as customer_insights_router
from app.pos.product_suggestions.routes import router as product_suggestions_router

# Master POS router — all POS endpoints live under /pos/...
# Protected by the X-API-Key header (see app/auth.py)
pos_router = APIRouter(prefix="/pos", dependencies=[Depends(require_api_key)])

pos_router.include_router(product_suggestions_router)
pos_router.include_router(autofill_router)
pos_router.include_router(billing_history_router)
pos_router.include_router(customer_insights_router)
