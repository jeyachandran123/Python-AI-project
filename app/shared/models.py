"""
Shared Pydantic models used across POS and ERP features.
Each feature can also define its own models inside its own folder.
"""

from pydantic import BaseModel
from typing import Optional


# ── Common base response ──────────────────────────────────────
class AIResponse(BaseModel):
    source: str = "local-ai"
    model: str = "ollama"


# ── Common request fields ─────────────────────────────────────
class DateRangeRequest(BaseModel):
    start_date: Optional[str] = None  # format: YYYY-MM-DD
    end_date: Optional[str] = None


class PaginationRequest(BaseModel):
    page: int = 1
    page_size: int = 20
