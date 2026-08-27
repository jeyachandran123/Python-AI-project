"""
POS — Billing History Feature
Fetch and summarise customer billing history with AI insights.
Endpoints:
  GET  /pos/billing-history/{customer_id}
  POST /pos/billing-history/summarise
"""

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field

from app.anonymizer import anonymize_product
from app.database import query_async
from app.db.queries import BILLING_HISTORY_LIST, BILLING_HISTORY_SUMMARY
from app.ollama_client import ask_ollama
from app.rate_limit import AI_RATE_LIMIT, DATA_RATE_LIMIT, limiter
from app.shared.exceptions import (
    ApplicationException,
    DatabaseException,
    RecordNotFoundException,
)
from app.shared.responses import ai_response, success

router = APIRouter(prefix="/billing-history", tags=["POS — Billing History"])


# ── Request model ─────────────────────────────────────────────
class SummariseRequest(BaseModel):
    customer_id: int = Field(gt=0)
    months: int = Field(default=3, ge=1, le=120)


# ── Endpoints ─────────────────────────────────────────────────
@router.get("/{customer_id}")
@limiter.limit(DATA_RATE_LIMIT)
async def get_billing_history(
    request: Request,
    customer_id: int,
    limit: int = Query(default=20, ge=1, le=100),
):
    """
    Fetch recent billing history for a customer.
    Returns list of past orders with categories and amounts.
    """
    try:
        history = await query_async(BILLING_HISTORY_LIST, (limit, customer_id))

        if not history:
            raise RecordNotFoundException("Customer billing history", customer_id)

        return success(history, f"Found {len(history)} billing records")

    except ApplicationException:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise DatabaseException() from exc


@router.post("/summarise")
@limiter.limit(AI_RATE_LIMIT)
async def summarise_billing(req: SummariseRequest, request: Request):
    """
    AI-generated summary of a customer's billing patterns.
    Anonymizes before sending to AI.
    """
    try:
        history = await query_async(
            BILLING_HISTORY_SUMMARY, (req.customer_id, req.months)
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

    except ApplicationException:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise DatabaseException() from exc
