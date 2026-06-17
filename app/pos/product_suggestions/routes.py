"""
POS — Product Suggestions Feature
Suggests complementary products during billing based on customer history.
Endpoint: POST /pos/product-suggestions/suggest
"""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.anonymizer import anonymize_product
from app.database import query
from app.db.queries import PRODUCT_CART_CATEGORIES, PRODUCT_SUGGESTIONS_HISTORY
from app.ollama_client import ask_ollama
from app.rate_limit import AI_RATE_LIMIT, limiter
from app.shared.exceptions import DatabaseException
from app.shared.responses import ai_response

router = APIRouter(prefix="/product-suggestions", tags=["POS — Product Suggestions"])


# ── Request & Response models ─────────────────────────────────
class SuggestRequest(BaseModel):
    customer_id: int
    current_cart: list[int] = []  # product IDs currently in cart


# ── Endpoints ─────────────────────────────────────────────────
@router.post("/suggest")
@limiter.limit(AI_RATE_LIMIT)
async def suggest_products(req: SuggestRequest, request: Request):
    """
    Suggest complementary products while billing a customer.
    Reads purchase history from MSSQL, anonymizes, asks local AI.
    """
    try:
        # 1. Get customer purchase history
        history = query(PRODUCT_SUGGESTIONS_HISTORY, (req.customer_id,))

        # 2. Get current cart product categories
        # `current_cart` is typed list[int] and validated by pydantic, so
        # only integer product IDs reach here. We cast again defensively and
        # build one "?" placeholder per ID — no user-supplied strings ever
        # touch the SQL template, making this safe from SQL injection.
        cart_items = []
        if req.current_cart:
            safe_ids = tuple(int(pid) for pid in req.current_cart)
            placeholders = ",".join("?" * len(safe_ids))
            # Only the placeholder *count* is interpolated — all values are
            # bound parameters (safe_ids). pydantic enforces list[int]
            # upstream; int() cast adds a second defensive layer.
            cart_items = query(
                PRODUCT_CART_CATEGORIES.format(placeholders=placeholders),  # nosec B608
                safe_ids,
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
        raise DatabaseException(str(e)) from e
