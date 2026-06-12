from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.database import query
from app.anonymizer import anonymize_product, anonymize_order_pattern
from app.ollama_client import ask_ollama

router = APIRouter(prefix="/pos", tags=["POS"])


# ─────────────────────────────────────────
# Request / Response Models
# ─────────────────────────────────────────


class ProductSuggestRequest(BaseModel):
    customer_id: int
    current_cart: list[int] = []  # product IDs currently in cart


class ProductSuggestResponse(BaseModel):
    suggestions: str
    source: str = "local-ai"


class AutoFillRequest(BaseModel):
    form_type: str  # e.g. "customer", "order", "product"
    partial_data: dict  # fields already filled by user


class AutoFillResponse(BaseModel):
    autofill: str
    source: str = "local-ai"


# ─────────────────────────────────────────
# 1. Product Suggestion
# ─────────────────────────────────────────


@router.post("/suggest-products", response_model=ProductSuggestResponse)
async def suggest_products(req: ProductSuggestRequest):
    """
    Suggest complementary products while billing.
    Reads customer purchase history from MSSQL.
    Anonymizes before sending to local AI.
    """
    try:
        # Step 1: Get customer's purchase history from MSSQL
        # TODO: Replace table/column names with your actual schema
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

        # Step 2: Get categories of items currently in cart
        cart_items = []
        if req.current_cart:
            placeholders = ",".join("?" * len(req.current_cart))
            cart_items = query(
                f"SELECT Category, PriceRange FROM Products WHERE ID IN ({placeholders})",
                tuple(req.current_cart),
            )

        # Step 3: Anonymize — strip product names, IDs, exact prices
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

        # Step 4: Build prompt
        prompt = f"""You are a smart POS billing assistant for a retail business in India.

Customer purchase history (anonymized categories only):
{safe_history if safe_history else "No history available — new customer"}

Items currently in cart (categories):
{safe_cart if safe_cart else "Cart is empty"}

Task: Suggest exactly 3 complementary product categories the customer might want to add.
Format your response as:
1. [Category] — [Brief reason why, max 10 words]
2. [Category] — [Brief reason why, max 10 words]
3. [Category] — [Brief reason why, max 10 words]

Keep it short, practical, and relevant to a retail business context."""

        # Step 5: Ask local Ollama AI
        suggestion = await ask_ollama(prompt)
        return ProductSuggestResponse(suggestions=suggestion)

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Product suggestion failed: {str(e)}"
        )


# ─────────────────────────────────────────
# 2. Auto-Fill Forms
# ─────────────────────────────────────────


@router.post("/autofill", response_model=AutoFillResponse)
async def autofill_form(req: AutoFillRequest):
    """
    Auto-fill POS form fields based on past patterns.
    Reads common form patterns from MSSQL.
    """
    try:
        # Step 1: Get common patterns for this form type
        # TODO: Create a FormPatterns table or adjust to your schema
        patterns = query(
            """
            SELECT TOP 20
                FormType,
                FieldName,
                CommonValue,
                Frequency
            FROM FormPatterns
            WHERE FormType = ?
            ORDER BY Frequency DESC
        """,
            (req.form_type,),
        )

        # Step 2: Build prompt (partial_data doesn't contain sensitive info
        # since it's just field names + user-entered values, not DB data)
        prompt = f"""You are a form assistant for a POS billing system.

Form type: {req.form_type}
Fields already filled by user: {req.partial_data}
Common values from past entries: {patterns[:10] if patterns else "No history yet"}

Task: Suggest values for any empty/missing fields.
Reply ONLY with a valid JSON object. Example:
{{"payment_terms": "30 days", "gst_rate": "18%", "discount": "5%"}}

Do not include fields that are already filled. Do not add any explanation."""

        # Step 3: Ask AI
        suggestion = await ask_ollama(prompt)
        return AutoFillResponse(autofill=suggestion)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Auto-fill failed: {str(e)}")
