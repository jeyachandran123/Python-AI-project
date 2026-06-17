"""
ERP — Sales Forecast Feature
AI-powered sales forecasting based on historical patterns.
Endpoints:
  POST /erp/sales-forecast/predict
  GET  /erp/sales-forecast/trends
"""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.database import query
from app.db.queries import SALES_FORECAST_TRENDS_6M, SALES_TRENDS_BY_MONTHS
from app.ollama_client import ask_ollama
from app.rate_limit import AI_RATE_LIMIT, DATA_RATE_LIMIT, limiter
from app.shared.exceptions import DatabaseException
from app.shared.responses import ai_response, success

router = APIRouter(prefix="/sales-forecast", tags=["ERP — Sales Forecast"])


# ── Request models ────────────────────────────────────────────
class ForecastRequest(BaseModel):
    period: str = "next_month"  # next_month / next_quarter
    category: str | None = None


# ── Endpoints ─────────────────────────────────────────────────
@router.post("/predict")
@limiter.limit(AI_RATE_LIMIT)
async def predict_sales(req: ForecastRequest, request: Request):
    """
    AI forecast for the next period based on historical sales trends.
    """
    try:
        trends = query(SALES_FORECAST_TRENDS_6M)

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
        raise DatabaseException(str(e)) from e


@router.get("/trends")
@limiter.limit(DATA_RATE_LIMIT)
async def get_sales_trends(request: Request, months: int = 6):
    """
    Fetch raw sales trend data from MSSQL (no AI — just data).
    """
    try:
        data = query(SALES_TRENDS_BY_MONTHS, (months,))

        return success(data, f"Sales trends for last {months} months")

    except Exception as e:
        raise DatabaseException(str(e)) from e
