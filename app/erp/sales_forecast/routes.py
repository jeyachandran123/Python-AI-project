"""
ERP — Sales Forecast Feature
AI-powered sales forecasting based on historical patterns.
Endpoints:
  POST /erp/sales-forecast/predict
  GET  /erp/sales-forecast/trends
"""

from typing import Literal

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field

from app.database import query_async
from app.db.queries import SALES_FORECAST_TRENDS_6M, SALES_TRENDS_BY_MONTHS
from app.ollama_client import ask_ollama
from app.rate_limit import AI_RATE_LIMIT, DATA_RATE_LIMIT, limiter
from app.shared.exceptions import ApplicationException, DatabaseException
from app.shared.responses import ai_response, success

router = APIRouter(prefix="/sales-forecast", tags=["ERP — Sales Forecast"])


# ── Request models ────────────────────────────────────────────
class ForecastRequest(BaseModel):
    period: Literal["next_month", "next_quarter"] = "next_month"
    category: str | None = Field(default=None, min_length=1, max_length=100)


# ── Endpoints ─────────────────────────────────────────────────
@router.post("/predict")
@limiter.limit(AI_RATE_LIMIT)
async def predict_sales(req: ForecastRequest, request: Request):
    """
    AI forecast for the next period based on historical sales trends.
    """
    try:
        trends = await query_async(SALES_FORECAST_TRENDS_6M)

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

    except ApplicationException:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise DatabaseException() from exc


@router.get("/trends")
@limiter.limit(DATA_RATE_LIMIT)
async def get_sales_trends(
    request: Request, months: int = Query(default=6, ge=1, le=120)
):
    """
    Fetch raw sales trend data from MSSQL (no AI — just data).
    """
    try:
        data = await query_async(SALES_TRENDS_BY_MONTHS, (months,))

        return success(data, f"Sales trends for last {months} months")

    except ApplicationException:
        raise
    except (KeyError, TypeError, ValueError) as exc:
        raise DatabaseException() from exc
