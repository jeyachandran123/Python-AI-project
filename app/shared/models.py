"""
Shared Pydantic models used across POS and ERP features.
Each feature can also define its own models inside its own folder.
"""

from pydantic import BaseModel, Field


# ── Common base response ──────────────────────────────────────
class AIResponse(BaseModel):
    source: str = "local-ai"
    model: str = "ollama"


# ── Common request fields ─────────────────────────────────────
class DateRangeRequest(BaseModel):
    start_date: str | None = None  # format: YYYY-MM-DD
    end_date: str | None = None


class PaginationRequest(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
