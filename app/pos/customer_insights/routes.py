"""
POS — Customer Insights Feature
AI-powered insights about customer behaviour and segment patterns.
Endpoints:
  POST /pos/customer-insights/profile
  POST /pos/customer-insights/segment-analysis
"""

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.anonymizer import anonymize_customer
from app.database import query_async
from app.db.queries import CUSTOMER_PROFILE, CUSTOMER_SEGMENT_ANALYSIS
from app.ollama_client import ask_ollama
from app.rate_limit import AI_RATE_LIMIT, limiter
from app.shared.exceptions import ApplicationException, DatabaseException
from app.shared.responses import ai_response

router = APIRouter(prefix="/customer-insights", tags=["POS — Customer Insights"])


# ── Request models ────────────────────────────────────────────
class ProfileRequest(BaseModel):
    customer_id: int = Field(gt=0)


class SegmentRequest(BaseModel):
    segment: str = Field(min_length=1, max_length=50)


# ── Endpoints ─────────────────────────────────────────────────
@router.post("/profile")
@limiter.limit(AI_RATE_LIMIT)
async def customer_profile(req: ProfileRequest, request: Request):
    """
    Generate an AI insight profile for a single customer.
    Based on purchase behaviour, frequency, and category preferences.
    """
    try:
        data = await query_async(CUSTOMER_PROFILE, (req.customer_id,))

        if not data:
            return ai_response("No data available for this customer.")

        # Anonymize
        safe = anonymize_customer(
            {
                "segment": data[0]["Segment"],
                "region": data[0]["Region"],
                "purchase_count": data[0]["TotalOrders"],
                "avg_order_value": data[0]["AvgOrderValue"],
            }
        )

        prompt = f"""You are a CRM assistant. Generate a brief customer insight profile.

Customer data (anonymized):
{safe}
Days since last order: {data[0]["DaysSinceLastOrder"]}

Provide:
1. Customer type (loyal / at-risk / new / occasional)
2. One action the sales team should take
3. Best time to follow up

Keep it under 60 words."""

        suggestion = await ask_ollama(prompt)
        return ai_response(suggestion)

    except ApplicationException:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise DatabaseException() from exc


@router.post("/segment-analysis")
@limiter.limit(AI_RATE_LIMIT)
async def segment_analysis(req: SegmentRequest, request: Request):
    """
    AI analysis of buying patterns for a customer segment.
    Useful for targeted promotions and stock planning.
    """
    try:
        data = await query_async(CUSTOMER_SEGMENT_ANALYSIS, (req.segment,))

        prompt = f"""Analyse buying patterns for the '{req.segment}' customer segment.

Data (anonymized categories only):
{data[:15]}

Provide:
1. Top 3 most popular categories for this segment
2. Peak buying months
3. One promotional strategy recommendation

Under 80 words. Business language only."""

        suggestion = await ask_ollama(prompt)
        return ai_response(suggestion)

    except ApplicationException:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise DatabaseException() from exc
