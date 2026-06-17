import httpx

from app.config import settings


async def ask_ollama(prompt: str, model: str | None = None) -> str:
    """Send a prompt to local Ollama — returns AI response as string."""
    model = model or settings.ollama_model

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.ollama_url}/api/generate",
            json={
                "model": model,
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
        return str(response.json()["response"]).strip()


async def list_models() -> list[str]:
    """Return list of locally available Ollama models."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(f"{settings.ollama_url}/api/tags")
        response.raise_for_status()
        return [m["name"] for m in response.json().get("models", [])]


async def is_ollama_running() -> bool:
    """Check if Ollama is running on this server."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            r = await client.get(f"{settings.ollama_url}/api/tags")
            return r.status_code == 200
    except Exception:
        return False
