"""
ERP — Inventory Feature
AI-powered inventory reorder suggestions based on stock levels and sales velocity.
Endpoints:
  POST /erp/inventory/suggest-reorder
  GET  /erp/inventory/low-stock
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from app.database import query
from app.anonymizer import anonymize_product
from app.ollama_client import ask_ollama
from app.shared.responses import success, ai_response
from app.shared.exceptions import DatabaseException

router = APIRouter(prefix="/inventory", tags=["ERP — Inventory"])


# ── Request models ────────────────────────────────────────────
class ReorderRequest(BaseModel):
    threshold: int = 20  # items below this stock level
    category: Optional[str] = None  # optional filter


# ── Endpoints ─────────────────────────────────────────────────
@router.post("/suggest-reorder")
async def suggest_reorder(req: ReorderRequest):
    """
    Suggest which items to reorder and how much.
    Based on current stock + average monthly sales velocity.
    """
    try:
        # TODO: update table/column names to match your schema
        base_sql = """
            SELECT
                p.Category,
                p.PriceRange,
                i.CurrentStock,
                ISNULL(AVG(oi.Quantity), 0)                     AS AvgMonthlySales,
                DATEDIFF(day, MAX(po.OrderDate), GETDATE())     AS LastReorderDaysAgo
            FROM Products p
            JOIN Inventory i ON p.ID = i.ProductID
            LEFT JOIN OrderItems oi ON p.ID = oi.ProductID
            LEFT JOIN PurchaseOrders po ON p.ID = po.ProductID
            WHERE i.CurrentStock < ?
        """
        params = [req.threshold]

        if req.category:
            base_sql += " AND p.Category = ?"
            params.append(req.category)

        base_sql += " GROUP BY p.Category, p.PriceRange, i.CurrentStock"
        low_stock = query(base_sql, tuple(params))

        if not low_stock:
            return ai_response("All stock levels are healthy. No reorders needed.")

        # Anonymize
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

        prompt = f"""You are an ERP inventory manager for a retail business in India.

Low stock items (anonymized):
{safe}

For each item provide:
- Reorder quantity (aim for 2 months of stock)
- Urgency: HIGH / MEDIUM / LOW
- One-line reason

Numbered list. Max 2 lines per item."""

        suggestion = await ask_ollama(prompt)
        return {**ai_response(suggestion), "item_count": len(low_stock)}

    except Exception as e:
        raise DatabaseException(str(e))


@router.get("/low-stock")
async def get_low_stock(threshold: int = 20):
    """
    Fetch list of low stock items from MSSQL (no AI — just data).
    """
    try:
        items = query(
            """
            SELECT p.Category, i.CurrentStock, i.ReorderLevel
            FROM Products p
            JOIN Inventory i ON p.ID = i.ProductID
            WHERE i.CurrentStock < ?
            ORDER BY i.CurrentStock ASC
        """,
            (threshold,),
        )

        return success(items, f"{len(items)} low stock items found")

    except Exception as e:
        raise DatabaseException(str(e))
