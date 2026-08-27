"""Lifecycle-managed HTTP client for the local Ollama service."""

from __future__ import annotations

import asyncio

import httpx

from app.config import settings
from app.logging_config import logger
from app.shared.exceptions import AIServiceException

_client: httpx.AsyncClient | None = None
_client_lock = asyncio.Lock()


async def get_ollama_client() -> httpx.AsyncClient:
    """Return a reusable client, creating it lazily when needed."""
    global _client
    if _client is None or _client.is_closed:
        async with _client_lock:
            if _client is None or _client.is_closed:
                _client = httpx.AsyncClient(
                    base_url=settings.ollama_url.rstrip("/"),
                    timeout=httpx.Timeout(
                        settings.ollama_generate_timeout_seconds,
                        connect=settings.ollama_connect_timeout_seconds,
                    ),
                )
    return _client


async def close_ollama_client() -> None:
    """Release the shared HTTP connection pool during application shutdown."""
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
    _client = None


async def ask_ollama(prompt: str, model: str | None = None) -> str:
    """Send a prompt to local Ollama and return its text response."""
    client = await get_ollama_client()
    try:
        response = await client.post(
            "/api/generate",
            json={
                "model": model or settings.ollama_model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.3,
                    "top_p": 0.9,
                    "num_predict": 512,
                },
            },
        )
        response.raise_for_status()
        result = response.json().get("response")
        if not isinstance(result, str):
            raise ValueError("Ollama response did not contain text")
        return result.strip()
    except (httpx.HTTPError, ValueError) as exc:
        logger.bind(event="ollama_generate_failed").warning(
            "Ollama generation request failed"
        )
        raise AIServiceException() from exc


async def list_models() -> list[str]:
    """Return the names of locally available Ollama models."""
    client = await get_ollama_client()
    try:
        response = await client.get(
            "/api/tags",
            timeout=httpx.Timeout(
                10.0, connect=settings.ollama_connect_timeout_seconds
            ),
        )
        response.raise_for_status()
        models = response.json().get("models", [])
        return [
            item["name"]
            for item in models
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        ]
    except (httpx.HTTPError, TypeError, ValueError, KeyError) as exc:
        raise AIServiceException() from exc


async def is_ollama_running() -> bool:
    """Return whether Ollama responds successfully within the health timeout."""
    client = await get_ollama_client()
    try:
        response = await client.get(
            "/api/tags",
            timeout=httpx.Timeout(5.0, connect=settings.ollama_connect_timeout_seconds),
        )
        return response.status_code == 200
    except httpx.HTTPError:
        return False
