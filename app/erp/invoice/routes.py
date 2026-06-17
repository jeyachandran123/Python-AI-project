"""
ERP — Invoice Feature
Auto-generates professional invoice content using AI.
Endpoints:
  POST /erp/invoice/generate
  POST /erp/invoice/suggest-terms
"""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.anonymizer import anonymize_invoice
from app.database import query
from app.db.queries import INVOICE_ORDER_DETAIL
from app.ollama_client import ask_ollama
from app.rate_limit import AI_RATE_LIMIT, limiter
from app.shared.exceptions import DatabaseException, RecordNotFoundException
from app.shared.responses import ai_response

router = APIRouter(prefix="/invoice", tags=["ERP — Invoice"])


class GenerateRequest(BaseModel):
    order_id: int


class TermsRequest(BaseModel):
    customer_segment: str
    order_value: float


@router.post("/generate")
@limiter.limit(AI_RATE_LIMIT)
async def generate_invoice(req: GenerateRequest, request: Request):
    """Auto-generate professional invoice content for an order."""
    try:
        order = query(INVOICE_ORDER_DETAIL, (req.order_id,))

        if not order:
            raise RecordNotFoundException("Order", req.order_id)

        safe = anonymize_invoice(
            {
                "item_count": order[0]["ItemCount"],
                "total": order[0]["SubTotal"],
                "payment_terms": order[0]["PaymentTerms"],
                "gst_rate": order[0]["GSTRate"],
                "order_type": order[0]["OrderType"],
            }
        )

        prompt = f"""You are a professional invoice content generator for an Indian business.

Order details (anonymized):
- Items: {safe["item_count"]}
- Approximate total: {safe["total_range"]}
- Payment terms: {safe["payment_terms"]}
- GST: {safe["gst_rate"]}%
- Type: {safe["order_type"]}

Generate:
1. Invoice title / description (1 line)
2. Payment terms note (1–2 lines)
3. GST breakdown note (1 line)
4. Standard T&C (3 bullet points)
5. Closing note (1 line)

Formal Indian business language. Under 200 words."""

        content = await ask_ollama(prompt)
        return {**ai_response(content), "order_id": req.order_id}

    except RecordNotFoundException:
        raise
    except Exception as e:
        raise DatabaseException(str(e)) from e


@router.post("/suggest-terms")
@limiter.limit(AI_RATE_LIMIT)
async def suggest_payment_terms(req: TermsRequest, request: Request):
    """AI suggests appropriate payment terms for a customer segment and order value."""
    try:
        prompt = f"""Suggest payment terms for a business invoice.

Customer segment: {req.customer_segment}
Order value range: {'high value' if req.order_value > 50000 else 'standard'}

Suggest:
1. Recommended payment terms (e.g. "Net 30", "50% advance")
2. Recommended credit limit
3. One risk note if applicable

Under 50 words."""

        suggestion = await ask_ollama(prompt)
        return ai_response(suggestion)

    except Exception as e:
        raise DatabaseException(str(e)) from e
