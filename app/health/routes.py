"""
Health Check — checks API, Ollama, and Database status.
Endpoints:
  GET /health/
  GET /health/ping
"""

import asyncio

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import test_connection_async
from app.logging_config import logger
from app.ollama_client import is_ollama_running, list_models
from app.shared.exceptions import AIServiceException

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/")
async def health_check():
    """Full system health check — API, Ollama, and Database."""
    ollama_ok, db_ok = await asyncio.gather(
        is_ollama_running(), test_connection_async()
    )

    try:
        models = await list_models() if ollama_ok else []
    except AIServiceException:
        logger.bind(event="ollama_model_list_failed").warning(
            "Ollama is online but its model list is unavailable"
        )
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


@router.get("/live")
async def liveness():
    """Process-only probe; dependency failures must not restart the app."""
    return {"status": "alive"}


@router.get("/ready")
async def readiness():
    """Dependency probe used to decide whether this instance can receive traffic."""
    ollama_ok, db_ok = await asyncio.gather(
        is_ollama_running(), test_connection_async()
    )
    body = {
        "status": "ready" if ollama_ok and db_ok else "not_ready",
        "services": {
            "ollama": "online" if ollama_ok else "offline",
            "database": "online" if db_ok else "offline",
        },
    }
    return JSONResponse(body, status_code=200 if ollama_ok and db_ok else 503)
