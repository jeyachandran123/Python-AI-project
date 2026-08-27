"""Regression tests for Phase 1 engineering-foundation behavior."""

from __future__ import annotations

import uuid
from typing import cast

import httpx
import pytest
from pydantic import ValidationError

from app import ollama_client
from app.config import Settings, settings
from app.database import build_in_clause
from app.main import app
from app.shared.exceptions import AIServiceException, DatabaseException


def test_generic_debug_environment_variable_is_ignored(monkeypatch):
    monkeypatch.setenv("DEBUG", "release")
    configured = Settings(_env_file=None)
    assert configured.debug is False


def test_development_cors_requires_explicit_debug():
    assert Settings(_env_file=None, APP_DEBUG=False).allowed_cors_origins == []
    assert Settings(_env_file=None, APP_DEBUG=True).allowed_cors_origins == ["*"]


def test_production_rejects_development_defaults():
    with pytest.raises(ValidationError, match="strong value"):
        Settings(_env_file=None, APP_ENV="production")


def test_production_accepts_explicit_secure_configuration():
    configured = Settings(
        _env_file=None,
        APP_ENV="production",
        api_key="a" * 64,
        cors_origins="https://erp.example.com",
        db_type="mssql",
        db_server="sql.example.com",
        db_name="erp",
        db_user="service-user",
        db_password="not-a-real-secret",  # noqa: S106 - validation-only fixture
    )
    assert configured.environment == "production"
    assert configured.allowed_cors_origins == ["https://erp.example.com"]


def test_parameterized_in_clause_contains_no_values():
    placeholders, params = build_in_clause([1, "malicious') OR 1=1 --"])
    assert placeholders == "(?,?)"
    assert "malicious" not in placeholders
    assert params == (1, "malicious') OR 1=1 --")


def test_empty_in_clause_is_rejected():
    with pytest.raises(ValueError, match="at least one"):
        build_in_clause([])


@pytest.mark.asyncio
async def test_request_id_is_propagated(no_auth_client):
    response = await no_auth_client.get(
        "/health/ping", headers={"X-Request-ID": "aspnet-request-123"}
    )
    assert response.headers["X-Request-ID"] == "aspnet-request-123"


@pytest.mark.asyncio
async def test_invalid_request_id_is_replaced(no_auth_client):
    response = await no_auth_client.get(
        "/health/ping", headers={"X-Request-ID": "x" * 129}
    )
    uuid.UUID(response.headers["X-Request-ID"])


@pytest.mark.asyncio
async def test_validation_error_uses_structured_contract(client):
    response = await client.post("/erp/chatbot/chat", json={"prompt": ""})
    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "REQUEST_VALIDATION_FAILED"
    assert body["error"]["request_id"] == response.headers["X-Request-ID"]


@pytest.mark.asyncio
async def test_database_error_does_not_leak_internal_detail(client, monkeypatch):
    async def fail_query(_sql: str, _params: tuple = ()) -> list[dict]:
        raise DatabaseException("SELECT password FROM private_table")

    monkeypatch.setattr("app.erp.inventory.routes.query_async", fail_query)
    response = await client.get("/erp/inventory/low-stock")
    assert response.status_code == 500
    body = response.json()
    assert body["error"]["code"] == "DATABASE_ERROR"
    assert "password" not in response.text
    assert "private_table" not in response.text


@pytest.mark.asyncio
async def test_unhandled_error_does_not_leak_internal_detail(monkeypatch):
    async def fail_query(_sql: str, _params: tuple = ()) -> list[dict]:
        raise RuntimeError("filesystem C:/private and token=super-secret")

    monkeypatch.setattr("app.erp.inventory.routes.query_async", fail_query)
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
            headers={"X-API-Key": settings.api_key.get_secret_value()},
        ) as test_client,
    ):
        response = await test_client.get("/erp/inventory/low-stock")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_SERVER_ERROR"
    assert "super-secret" not in response.text
    assert "C:/private" not in response.text


@pytest.mark.asyncio
async def test_framework_http_error_uses_structured_contract(no_auth_client):
    response = await no_auth_client.get("/route-that-does-not-exist")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "HTTP_404"


@pytest.mark.asyncio
async def test_readiness_fails_without_critical_dependencies(
    no_auth_client, monkeypatch
):
    async def unavailable() -> bool:
        return False

    async def available() -> bool:
        return True

    monkeypatch.setattr("app.health.routes.is_ollama_running", unavailable)
    monkeypatch.setattr("app.health.routes.test_connection_async", available)
    response = await no_auth_client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


@pytest.mark.asyncio
async def test_ollama_client_parses_successful_response(monkeypatch):
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/generate"
        return httpx.Response(200, json={"response": "  generated text  "})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://ollama.test"
    ) as mock_client:
        typed_client = cast(httpx.AsyncClient, mock_client)

        async def get_client() -> httpx.AsyncClient:
            return typed_client

        monkeypatch.setattr(ollama_client, "get_ollama_client", get_client)
        assert await ollama_client.ask_ollama("prompt") == "generated text"


@pytest.mark.asyncio
async def test_ollama_client_maps_invalid_response_to_safe_exception(monkeypatch):
    transport = httpx.MockTransport(
        lambda _request: httpx.Response(200, json={"unexpected": True})
    )
    async with httpx.AsyncClient(
        transport=transport, base_url="http://ollama.test"
    ) as mock_client:
        typed_client = cast(httpx.AsyncClient, mock_client)

        async def get_client() -> httpx.AsyncClient:
            return typed_client

        monkeypatch.setattr(ollama_client, "get_ollama_client", get_client)
        with pytest.raises(AIServiceException):
            await ollama_client.ask_ollama("prompt")
