"""Tests for API key authentication (app/auth.py)."""

import pytest


@pytest.mark.asyncio
async def test_protected_endpoint_without_key_returns_401(no_auth_client):
    response = await no_auth_client.get("/erp/inventory/low-stock")
    assert response.status_code == 401
    assert "X-API-Key" in response.json()["detail"]
    assert response.json()["error"]["code"] == "AUTHENTICATION_FAILED"


@pytest.mark.asyncio
async def test_protected_endpoint_with_wrong_key_returns_401(no_auth_client):
    response = await no_auth_client.get(
        "/erp/inventory/low-stock", headers={"X-API-Key": "wrong-key"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_protected_endpoint_with_correct_key_succeeds(client):
    response = await client.get("/erp/inventory/low-stock")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_health_endpoint_is_public(no_auth_client):
    response = await no_auth_client.get("/health/")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_root_endpoint_is_public(no_auth_client):
    response = await no_auth_client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["app"] == "ERP/POS AI Middleware"
