"""POS product-suggestion HTTP routes."""

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.pos.product_suggestions.service import suggest_products_for_customer
from app.rate_limit import AI_RATE_LIMIT, limiter

router = APIRouter(prefix="/product-suggestions", tags=["POS — Product Suggestions"])


class SuggestRequest(BaseModel):
    customer_id: int = Field(gt=0)
    current_cart: list[int] = Field(default_factory=list, max_length=100)


@router.post("/suggest")
@limiter.limit(AI_RATE_LIMIT)
async def suggest_products(req: SuggestRequest, request: Request) -> dict:
    """Suggest complementary product categories for the active cart."""
    return await suggest_products_for_customer(req.customer_id, req.current_cart)
