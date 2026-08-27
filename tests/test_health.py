"""Tests for the health check endpoints (app/health)."""

import pytest


@pytest.mark.asyncio
async def test_ping(no_auth_client):
    response = await no_auth_client.get("/health/ping")
    assert response.status_code == 200
    assert response.json() == {"ping": "pong"}


@pytest.mark.asyncio
async def test_liveness_does_not_depend_on_database_or_ollama(no_auth_client):
    response = await no_auth_client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


@pytest.mark.asyncio
async def test_health_check_reports_database_status(no_auth_client):
    response = await no_auth_client.get("/health/")
    assert response.status_code == 200

    body = response.json()
    assert "status" in body
    assert "services" in body
    assert body["services"]["api"] == "online"
    # The bundled SQLite sample DB should always be reachable
    assert body["services"]["database"] == "online"
