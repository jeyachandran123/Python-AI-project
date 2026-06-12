"""
POS — Autofill Feature
Auto-fills form fields based on past entry patterns.
Endpoint: POST /pos/autofill/fill
"""

from fastapi import APIRouter
from pydantic import BaseModel
from app.database import query
from app.ollama_client import ask_ollama
from app.shared.responses import ai_response
from app.shared.exceptions import DatabaseException

router = APIRouter(prefix="/autofill", tags=["POS — Autofill"])


# ── Request model ─────────────────────────────────────────────
class AutoFillRequest(BaseModel):
    form_type: str  # e.g. "customer", "order", "product"
    partial_data: dict  # fields already filled by user


# ── Endpoints ─────────────────────────────────────────────────
@router.post("/fill")
async def autofill_form(req: AutoFillRequest):
    """
    Pre-fill empty form fields based on past patterns.
    Returns JSON of suggested field values.
    """
    try:
        # TODO: Create a FormPatterns table or adjust to your schema
        patterns = query(
            """
            SELECT TOP 20 FormType, FieldName, CommonValue, Frequency
            FROM FormPatterns
            WHERE FormType = ?
            ORDER BY Frequency DESC
        """,
            (req.form_type,),
        )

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
        raise DatabaseException(str(e))
