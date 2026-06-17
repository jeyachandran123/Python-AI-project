"""
ERP — Inventory Feature
AI-powered inventory reorder suggestions based on stock levels and sales velocity.
Endpoints:
  POST /erp/inventory/suggest-reorder
  GET  /erp/inventory/low-stock
"""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.anonymizer import anonymize_product
from app.database import query
from app.db.queries import (
    INVENTORY_LOW_STOCK,
    INVENTORY_REORDER_BASE,
    INVENTORY_REORDER_SUFFIX,
)
from app.ollama_client import ask_ollama
from app.rate_limit import AI_RATE_LIMIT, DATA_RATE_LIMIT, limiter
from app.shared.exceptions import DatabaseException
from app.shared.responses import ai_response, success

router = APIRouter(prefix="/inventory", tags=["ERP — Inventory"])


class ReorderRequest(BaseModel):
    threshold: int = 20
    category: str | None = None


@router.post("/suggest-reorder")
@limiter.limit(AI_RATE_LIMIT)
async def suggest_reorder(req: ReorderRequest, request: Request):
    """Suggest which items to reorder and how much, based on stock + sales velocity."""
    try:
        sql = INVENTORY_REORDER_BASE
        params: list[int | str] = [req.threshold]

        if req.category:
            sql += " AND p.Category = ?"
            params.append(req.category)

        sql += INVENTORY_REORDER_SUFFIX
        low_stock = query(sql, tuple(params))

        if not low_stock:
            return ai_response("All stock levels are healthy. No reorders needed.")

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
        raise DatabaseException(str(e)) from e


@router.get("/low-stock")
@limiter.limit(DATA_RATE_LIMIT)
async def get_low_stock(request: Request, threshold: int = 20):
    """Fetch list of low stock items (no AI — just data)."""
    try:
        items = query(INVENTORY_LOW_STOCK, (threshold,))
        return success(items, f"{len(items)} low stock items found")
    except Exception as e:
        raise DatabaseException(str(e)) from e
