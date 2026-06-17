"""
POS — Customer Insights Feature
AI-powered insights about customer behaviour and segment patterns.
Endpoints:
  POST /pos/customer-insights/profile
  POST /pos/customer-insights/segment-analysis
"""

from fastapi import APIRouter
from pydantic import BaseModel
from app.database import query
from app.anonymizer import anonymize_customer
from app.ollama_client import ask_ollama
from app.shared.responses import ai_response
from app.shared.exceptions import DatabaseException

router = APIRouter(prefix="/customer-insights", tags=["POS — Customer Insights"])


# ── Request models ────────────────────────────────────────────
class ProfileRequest(BaseModel):
    customer_id: int


class SegmentRequest(BaseModel):
    segment: str  # e.g. "retail", "wholesale", "corporate"


# ── Endpoints ─────────────────────────────────────────────────
@router.post("/profile")
async def customer_profile(req: ProfileRequest):
    """
    Generate an AI insight profile for a single customer.
    Based on purchase behaviour, frequency, and category preferences.
    """
    try:
        # TODO: update table/column names to match your schema
        data = query(
            """
            SELECT
                c.Segment,
                c.Region,
                COUNT(DISTINCT o.ID)        AS TotalOrders,
                AVG(o.TotalAmount)          AS AvgOrderValue,
                DATEDIFF(day, MAX(o.OrderDate), GETDATE()) AS DaysSinceLastOrder
            FROM Customers c
            JOIN Orders o ON c.ID = o.CustomerID
            WHERE c.ID = ?
            GROUP BY c.Segment, c.Region
        """,
            (req.customer_id,),
        )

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

    except Exception as e:
        raise DatabaseException(str(e))


@router.post("/segment-analysis")
async def segment_analysis(req: SegmentRequest):
    """
    AI analysis of buying patterns for a customer segment.
    Useful for targeted promotions and stock planning.
    """
    try:
        data = query(
            """
            SELECT
                p.Category,
                COUNT(*)            AS PurchaseCount,
                AVG(oi.Quantity)    AS AvgQty,
                MONTH(o.OrderDate)  AS Month
            FROM Orders o
            JOIN Customers c ON o.CustomerID = c.ID
            JOIN OrderItems oi ON o.ID = oi.OrderID
            JOIN Products p ON oi.ProductID = p.ID
            WHERE c.Segment = ?
            GROUP BY p.Category, MONTH(o.OrderDate)
            ORDER BY PurchaseCount DESC
        """,
            (req.segment,),
        )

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

    except Exception as e:
        raise DatabaseException(str(e))
