"""
ERP — Purchase Orders Feature
AI suggestions for purchase order creation and supplier selection.
Endpoints:
  GET  /erp/purchase-orders/
  POST /erp/purchase-orders/suggest
"""

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field

from app.anonymizer import anonymize_product
from app.database import query_async
from app.db.queries import PURCHASE_ORDERS_LIST, PURCHASE_ORDERS_LOW_STOCK
from app.ollama_client import ask_ollama
from app.rate_limit import AI_RATE_LIMIT, DATA_RATE_LIMIT, limiter
from app.shared.exceptions import ApplicationException, DatabaseException
from app.shared.responses import ai_response, success

router = APIRouter(prefix="/purchase-orders", tags=["ERP — Purchase Orders"])


# ── Request models ────────────────────────────────────────────
class POSuggestRequest(BaseModel):
    category: str | None = Field(default=None, min_length=1, max_length=100)
    threshold: int = Field(default=20, ge=0, le=1_000_000)


# ── Endpoints ─────────────────────────────────────────────────
@router.get("/")
@limiter.limit(DATA_RATE_LIMIT)
async def list_purchase_orders(
    request: Request, limit: int = Query(default=20, ge=1, le=100)
):
    """
    Fetch recent purchase orders from MSSQL.
    """
    try:
        orders = await query_async(PURCHASE_ORDERS_LIST, (limit,))

        return success(orders, f"{len(orders)} purchase orders found")

    except ApplicationException:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise DatabaseException() from exc


@router.post("/suggest")
@limiter.limit(AI_RATE_LIMIT)
async def suggest_purchase_order(req: POSuggestRequest, request: Request):
    """
    AI suggestion for which items to raise a purchase order for.
    Based on stock levels and sales velocity.
    """
    try:
        low_stock = await query_async(PURCHASE_ORDERS_LOW_STOCK, (req.threshold,))

        if not low_stock:
            return ai_response(
                "No purchase orders needed at this time. Stock levels are sufficient."
            )

        safe = [
            anonymize_product(
                {
                    "category": r["Category"],
                    "price": 0,
                    "stock": r["CurrentStock"],
                    "monthly_sales": r["AvgMonthlySales"],
                }
            )
            for r in low_stock
        ]

        prompt = f"""You are a procurement assistant for a retail business in India.

Items that need purchase orders (anonymized):
{safe}

For each item suggest:
- Order quantity (2 months supply)
- Priority: URGENT / NORMAL / PLANNED
- Suggested delivery timeline

Numbered list. Max 2 lines per item. Under 120 words total."""

        suggestion = await ask_ollama(prompt)
        return {**ai_response(suggestion), "item_count": len(low_stock)}

    except ApplicationException:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise DatabaseException() from exc
