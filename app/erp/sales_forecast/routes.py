"""
ERP — Sales Forecast Feature
AI-powered sales forecasting based on historical patterns.
Endpoints:
  POST /erp/sales-forecast/predict
  GET  /erp/sales-forecast/trends
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from app.database import query
from app.ollama_client import ask_ollama
from app.shared.responses import success, ai_response
from app.shared.exceptions import DatabaseException

router = APIRouter(prefix="/sales-forecast", tags=["ERP — Sales Forecast"])


# ── Request models ────────────────────────────────────────────
class ForecastRequest(BaseModel):
    period: str = "next_month"  # next_month / next_quarter
    category: Optional[str] = None


# ── Endpoints ─────────────────────────────────────────────────
@router.post("/predict")
async def predict_sales(req: ForecastRequest):
    """
    AI forecast for the next period based on historical sales trends.
    """
    try:
        # TODO: update table/column names to match your schema
        trends = query(
            """
            SELECT
                p.Category,
                MONTH(o.OrderDate)  AS Month,
                YEAR(o.OrderDate)   AS Year,
                COUNT(o.ID)         AS OrderCount,
                SUM(oi.Quantity)    AS TotalQty
            FROM Orders o
            JOIN OrderItems oi ON o.ID = oi.OrderID
            JOIN Products p ON oi.ProductID = p.ID
            WHERE o.OrderDate >= DATEADD(month, -6, GETDATE())
            GROUP BY p.Category, MONTH(o.OrderDate), YEAR(o.OrderDate)
            ORDER BY Year, Month
        """
        )

        if req.category:
            trends = [t for t in trends if t["Category"] == req.category]

        prompt = f"""You are a sales analyst for a retail business in India.

Sales data — last 6 months (anonymized categories):
{trends}

Forecast for: {req.period}

Provide:
1. Expected trend per category (growing / stable / declining)
2. Top 3 categories likely to perform best
3. One recommendation to improve sales

Concise, under 120 words."""

        forecast = await ask_ollama(prompt)
        return ai_response(forecast)

    except Exception as e:
        raise DatabaseException(str(e))


@router.get("/trends")
async def get_sales_trends(months: int = 6):
    """
    Fetch raw sales trend data from MSSQL (no AI — just data).
    """
    try:
        data = query(
            """
            SELECT
                p.Category,
                MONTH(o.OrderDate) AS Month,
                COUNT(o.ID)        AS OrderCount,
                SUM(oi.Quantity)   AS TotalQty
            FROM Orders o
            JOIN OrderItems oi ON o.ID = oi.OrderID
            JOIN Products p ON oi.ProductID = p.ID
            WHERE o.OrderDate >= DATEADD(month, -?, GETDATE())
            GROUP BY p.Category, MONTH(o.OrderDate)
            ORDER BY Month DESC
        """,
            (months,),
        )

        return success(data, f"Sales trends for last {months} months")

    except Exception as e:
        raise DatabaseException(str(e))
