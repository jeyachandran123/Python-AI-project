"""
Health Check — checks API, Ollama, and Database status.
Endpoints:
  GET /health/
  GET /health/ping
"""

from fastapi import APIRouter

from app.config import settings
from app.database import test_connection
from app.ollama_client import is_ollama_running, list_models

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/")
async def health_check():
    """Full system health check — API, Ollama, and Database."""
    ollama_ok = await is_ollama_running()
    db_ok = test_connection()

    try:
        models = await list_models() if ollama_ok else []
    except Exception:
        models = []

    return {
        "status": "ok" if (ollama_ok and db_ok) else "degraded",
        "services": {
            "api": "online",
            "ollama": "online" if ollama_ok else "offline",
            "database": "online" if db_ok else "offline",
        },
        "ollama_model": settings.ollama_model,
        "available_models": models,
    }


@router.get("/ping")
async def ping():
    return {"ping": "pong"}
