"""
POS — Billing History Feature
Fetch and summarise customer billing history with AI insights.
Endpoints:
  GET  /pos/billing-history/{customer_id}
  POST /pos/billing-history/summarise
"""

from fastapi import APIRouter
from pydantic import BaseModel
from app.database import query
from app.anonymizer import anonymize_product
from app.ollama_client import ask_ollama
from app.shared.responses import success, ai_response
from app.shared.exceptions import RecordNotFoundException, DatabaseException

router = APIRouter(prefix="/billing-history", tags=["POS — Billing History"])


# ── Request model ─────────────────────────────────────────────
class SummariseRequest(BaseModel):
    customer_id: int
    months: int = 3  # how many months of history to summarise


# ── Endpoints ─────────────────────────────────────────────────
@router.get("/{customer_id}")
async def get_billing_history(customer_id: int, limit: int = 20):
    """
    Fetch recent billing history for a customer.
    Returns list of past orders with categories and amounts.
    """
    try:
        # TODO: update table/column names to match your schema
        history = query(
            """
            SELECT TOP (?)
                o.OrderDate,
                COUNT(oi.ID)            AS ItemCount,
                p.Category,
                SUM(oi.Quantity)        AS TotalQty
            FROM Orders o
            JOIN OrderItems oi ON o.ID = oi.OrderID
            JOIN Products p ON oi.ProductID = p.ID
            WHERE o.CustomerID = ?
            GROUP BY o.OrderDate, p.Category
            ORDER BY o.OrderDate DESC
        """,
            (limit, customer_id),
        )

        if not history:
            raise RecordNotFoundException("Customer billing history", customer_id)

        return success(history, f"Found {len(history)} billing records")

    except RecordNotFoundException:
        raise
    except Exception as e:
        raise DatabaseException(str(e))


@router.post("/summarise")
async def summarise_billing(req: SummariseRequest):
    """
    AI-generated summary of a customer's billing patterns.
    Anonymizes before sending to AI.
    """
    try:
        history = query(
            """
            SELECT
                p.Category,
                COUNT(*)            AS OrderCount,
                SUM(oi.Quantity)    AS TotalQty,
                MONTH(o.OrderDate)  AS Month
            FROM Orders o
            JOIN OrderItems oi ON o.ID = oi.OrderID
            JOIN Products p ON oi.ProductID = p.ID
            WHERE o.CustomerID = ?
              AND o.OrderDate >= DATEADD(month, -?, GETDATE())
            GROUP BY p.Category, MONTH(o.OrderDate)
            ORDER BY OrderCount DESC
        """,
            (req.customer_id, req.months),
        )

        if not history:
            return ai_response("No billing history found for this customer.")

        # Anonymize
        safe = [
            anonymize_product(
                {
                    "category": r["Category"],
                    "price": 0,
                    "stock": 0,
                    "monthly_sales": r["OrderCount"],
                }
            )
            for r in history
        ]

        prompt = f"""Summarise this customer's buying patterns over the last {req.months} months.
Data (anonymized): {safe}

Provide:
1. Top 2 most purchased categories
2. Buying frequency (regular / occasional / one-time)
3. One recommendation for the sales team

Keep it under 80 words. Use simple business language."""

        suggestion = await ask_ollama(prompt)
        return ai_response(suggestion)

    except Exception as e:
        raise DatabaseException(str(e))
