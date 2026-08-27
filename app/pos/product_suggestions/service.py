"""Business orchestration for POS product suggestions."""

from __future__ import annotations

from app import ollama_client
from app.anonymizer import anonymize_product
from app.database import build_in_clause, query_async
from app.db.queries import PRODUCT_CART_CATEGORIES, PRODUCT_SUGGESTIONS_HISTORY
from app.shared.responses import ai_response


async def suggest_products_for_customer(
    customer_id: int, current_cart: list[int]
) -> dict:
    """Build an anonymized customer/cart context and request suggestions."""
    history = await query_async(PRODUCT_SUGGESTIONS_HISTORY, (customer_id,))

    cart_items: list[dict] = []
    if current_cart:
        placeholders, params = build_in_clause(current_cart)
        cart_items = await query_async(
            PRODUCT_CART_CATEGORIES.format(placeholders=placeholders),  # nosec B608
            params,
        )

    safe_history = [
        anonymize_product(
            {
                "category": row["Category"],
                "price": 0,
                "stock": 0,
                "monthly_sales": row["PurchaseCount"],
            }
        )
        for row in history
    ]
    safe_cart = [
        anonymize_product(
            {
                "category": row["Category"],
                "price": 0,
                "stock": 0,
                "monthly_sales": 0,
            }
        )
        for row in cart_items
    ]

    prompt = f"""You are a smart POS billing assistant for a retail business in India.

Customer purchase history (anonymized categories only):
{safe_history if safe_history else "No history — new customer"}

Items currently in cart:
{safe_cart if safe_cart else "Cart is empty"}

Suggest exactly 3 complementary product categories. Format:
1. [Category] — [Reason, max 10 words]
2. [Category] — [Reason, max 10 words]
3. [Category] — [Reason, max 10 words]"""

    suggestion = await ollama_client.ask_ollama(prompt)
    return ai_response(suggestion)
