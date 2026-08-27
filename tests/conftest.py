"""
Shared pytest fixtures.

- `client`: an httpx AsyncClient pre-configured with the X-API-Key
  header so tests don't need to repeat auth boilerplate.
- `no_auth_client`: a client WITHOUT the API key, for testing the
  auth dependency itself.
- `mock_ollama`: monkeypatches app.ollama_client.ask_ollama so tests
  never make real network calls to a local Ollama instance.

Tests run against the bundled sample SQLite database
(sample_db/sample.db), which is created automatically by the
`ensure_sample_db` fixture if it doesn't exist yet.
"""

import subprocess
import sys
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.main import app

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_DB = REPO_ROOT / "sample_db" / "sample.db"


@pytest.fixture(scope="session", autouse=True)
def ensure_sample_db():
    """Make sure the sample SQLite DB exists before any test runs."""
    if not SAMPLE_DB.exists():
        subprocess.run(  # noqa: S603 - uses sys.executable, not user input
            [sys.executable, str(REPO_ROOT / "sample_db" / "seed.py")],
            check=True,
        )
    yield


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with (
        app.router.lifespan_context(app),
        AsyncClient(
            transport=transport,
            base_url="http://test",
            headers={"X-API-Key": settings.api_key.get_secret_value()},
        ) as ac,
    ):
        yield ac


@pytest.fixture
async def no_auth_client():
    transport = ASGITransport(app=app)
    async with (
        app.router.lifespan_context(app),
        AsyncClient(transport=transport, base_url="http://test") as ac,
    ):
        yield ac


@pytest.fixture
def mock_ollama(monkeypatch):
    """Replace ask_ollama with a fixed response across all routes."""

    async def _fake_ask_ollama(prompt: str, model: str | None = None) -> str:
        return "MOCKED_AI_RESPONSE"

    # Patch at the source module AND in every module that imported the
    # name directly (since `from app.ollama_client import ask_ollama`
    # binds a local reference that monkeypatching the source won't affect).
    monkeypatch.setattr("app.ollama_client.ask_ollama", _fake_ask_ollama)

    import importlib
    import pkgutil

    import app

    for module_info in pkgutil.walk_packages(app.__path__, prefix="app."):
        if module_info.name.endswith("routes"):
            try:
                module = importlib.import_module(module_info.name)
            except Exception as exc:  # noqa: S112 - log then skip unimportable modules
                import logging

                logging.debug(
                    "mock_ollama: could not import %s: %s", module_info.name, exc
                )
                continue
            if hasattr(module, "ask_ollama"):
                monkeypatch.setattr(module, "ask_ollama", _fake_ask_ollama)

    return _fake_ask_ollama
