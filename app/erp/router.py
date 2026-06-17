"""
ERP Master Router — registers all ERP feature routers in one place.
To add a new ERP feature:
  1. Create a new folder inside app/erp/your_feature/
  2. Add routes.py inside it
  3. Import and include it here
"""

from fastapi import APIRouter, Depends

from app.auth import require_api_key
from app.erp.chatbot.routes import router as chatbot_router
from app.erp.inventory.routes import router as inventory_router
from app.erp.invoice.routes import router as invoice_router
from app.erp.purchase_orders.routes import router as purchase_orders_router
from app.erp.sales_forecast.routes import router as sales_forecast_router

# Master ERP router — all ERP endpoints live under /erp/...
# Protected by the X-API-Key header (see app/auth.py)
erp_router = APIRouter(prefix="/erp", dependencies=[Depends(require_api_key)])

erp_router.include_router(inventory_router)
erp_router.include_router(invoice_router)
erp_router.include_router(sales_forecast_router)
erp_router.include_router(purchase_orders_router)
erp_router.include_router(chatbot_router)
