"""
ERP — Purchase Orders Feature
AI suggestions for purchase order creation and supplier selection.
Endpoints:
  GET  /erp/purchase-orders/
  POST /erp/purchase-orders/suggest
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from app.database import query
from app.anonymizer import anonymize_product
from app.ollama_client import ask_ollama
from app.shared.responses import success, ai_response
from app.shared.exceptions import DatabaseException

router = APIRouter(prefix="/purchase-orders", tags=["ERP — Purchase Orders"])


# ── Request models ────────────────────────────────────────────
class POSuggestRequest(BaseModel):
    category: Optional[str] = None
    threshold: int = 20


# ── Endpoints ─────────────────────────────────────────────────
@router.get("/")
async def list_purchase_orders(limit: int = 20):
    """
    Fetch recent purchase orders from MSSQL.
    """
    try:
        # TODO: update table/column names to match your schema
        orders = query(
            """
            SELECT TOP (?)
                po.OrderDate,
                po.Status,
                po.ExpectedDelivery,
                p.Category,
                po.OrderQuantity
            FROM PurchaseOrders po
            JOIN Products p ON po.ProductID = p.ID
            ORDER BY po.OrderDate DESC
        """,
            (limit,),
        )

        return success(orders, f"{len(orders)} purchase orders found")

    except Exception as e:
        raise DatabaseException(str(e))


@router.post("/suggest")
async def suggest_purchase_order(req: POSuggestRequest):
    """
    AI suggestion for which items to raise a purchase order for.
    Based on stock levels and sales velocity.
    """
    try:
        low_stock = query(
            """
            SELECT
                p.Category,
                i.CurrentStock,
                ISNULL(AVG(oi.Quantity), 0)     AS AvgMonthlySales,
                MAX(po.OrderQuantity)           AS LastOrderQty
            FROM Products p
            JOIN Inventory i ON p.ID = i.ProductID
            LEFT JOIN OrderItems oi ON p.ID = oi.ProductID
            LEFT JOIN PurchaseOrders po ON p.ID = po.ProductID
            WHERE i.CurrentStock < ?
            GROUP BY p.Category, i.CurrentStock
        """,
            (req.threshold,),
        )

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

    except Exception as e:
        raise DatabaseException(str(e))
