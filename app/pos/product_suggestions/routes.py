"""
POS — Product Suggestions Feature
Suggests complementary products during billing based on customer history.
Endpoint: POST /pos/product-suggestions/suggest
"""

from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.database import query
from app.anonymizer import anonymize_product
from app.ollama_client import ask_ollama
from app.shared.responses import ai_response
from app.shared.exceptions import DatabaseException, OllamaUnavailableException

router = APIRouter(prefix="/product-suggestions", tags=["POS — Product Suggestions"])


# ── Request & Response models ─────────────────────────────────
class SuggestRequest(BaseModel):
    customer_id: int
    current_cart: list[int] = Field(default_factory=list)  # product IDs currently in cart


# ── Endpoints ─────────────────────────────────────────────────
@router.post("/suggest")
async def suggest_products(req: SuggestRequest):
    """
    Suggest complementary products while billing a customer.
    Reads purchase history from MSSQL, anonymizes, asks local AI.
    """
    try:
        # 1. Get customer purchase history from MSSQL
        # TODO: update table/column names to match your schema
        history = query(
            """
            SELECT TOP 20
                p.Category,
                p.PriceRange,
                COUNT(*) AS PurchaseCount,
                SUM(oi.Quantity) AS TotalQty
            FROM OrderItems oi
            JOIN Products p ON oi.ProductID = p.ID
            JOIN Orders o ON oi.OrderID = o.ID
            WHERE o.CustomerID = ?
            GROUP BY p.Category, p.PriceRange
            ORDER BY PurchaseCount DESC
        """,
            (req.customer_id,),
        )

        # 2. Get current cart product categories
        cart_items = []
        if req.current_cart:
            placeholders = ",".join("?" * len(req.current_cart))
            cart_items = query(
                f"SELECT Category, PriceRange FROM Products WHERE ID IN ({placeholders})",
                tuple(req.current_cart),
            )

        # 3. Anonymize — no product names, IDs, or exact prices sent to AI
        safe_history = [
            anonymize_product(
                {
                    "category": r["Category"],
                    "price": 0,
                    "stock": 0,
                    "monthly_sales": r["PurchaseCount"],
                }
            )
            for r in history
        ]
        safe_cart = [
            anonymize_product(
                {"category": r["Category"], "price": 0, "stock": 0, "monthly_sales": 0}
            )
            for r in cart_items
        ]

        # 4. Build prompt
        prompt = f"""You are a smart POS billing assistant for a retail business in India.

Customer purchase history (anonymized categories only):
{safe_history if safe_history else "No history — new customer"}

Items currently in cart:
{safe_cart if safe_cart else "Cart is empty"}

Suggest exactly 3 complementary product categories. Format:
1. [Category] — [Reason, max 10 words]
2. [Category] — [Reason, max 10 words]
3. [Category] — [Reason, max 10 words]"""

        # 5. Ask local Ollama
        suggestion = await ask_ollama(prompt)
        return ai_response(suggestion)

    except Exception as e:
        raise DatabaseException(str(e))
