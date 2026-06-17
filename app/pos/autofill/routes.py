"""
POS — Autofill Feature
Auto-fills form fields based on past entry patterns.
Endpoint: POST /pos/autofill/fill
"""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.database import query
from app.db.queries import AUTOFILL_PATTERNS
from app.ollama_client import ask_ollama
from app.rate_limit import AI_RATE_LIMIT, limiter
from app.shared.exceptions import DatabaseException
from app.shared.responses import ai_response

router = APIRouter(prefix="/autofill", tags=["POS — Autofill"])


# ── Request model ─────────────────────────────────────────────
class AutoFillRequest(BaseModel):
    form_type: str  # e.g. "customer", "order", "product"
    partial_data: dict  # fields already filled by user


# ── Endpoints ─────────────────────────────────────────────────
@router.post("/fill")
@limiter.limit(AI_RATE_LIMIT)
async def autofill_form(req: AutoFillRequest, request: Request):
    """
    Pre-fill empty form fields based on past patterns.
    Returns JSON of suggested field values.
    """
    try:
        patterns = query(AUTOFILL_PATTERNS, (req.form_type,))

        prompt = f"""You are a form assistant for a POS billing system.

Form type: {req.form_type}
Fields already filled: {req.partial_data}
Common values from past entries: {patterns[:10] if patterns else "No history yet"}

Suggest values for empty fields.
Reply ONLY with valid JSON. Example: {{"payment_terms": "30 days", "gst_rate": "18%"}}
Do not include already filled fields. No explanation."""

        suggestion = await ask_ollama(prompt)
        return ai_response(suggestion)

    except Exception as e:
        raise DatabaseException(str(e)) from e
