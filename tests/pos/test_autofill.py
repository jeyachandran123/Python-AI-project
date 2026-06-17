"""Tests for POS — Autofill feature (app/pos/autofill)."""

import pytest


@pytest.mark.asyncio
async def test_autofill_returns_ai_suggestion(client, mock_ollama):
    response = await client.post(
        "/pos/autofill/fill",
        json={
            "form_type": "order",
            "partial_data": {"customer_name": "Test Co"},
        },
    )
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert body["suggestion"] == "MOCKED_AI_RESPONSE"


@pytest.mark.asyncio
async def test_autofill_with_customer_form(client, mock_ollama):
    response = await client.post(
        "/pos/autofill/fill",
        json={
            "form_type": "customer",
            "partial_data": {"region": "South"},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"


@pytest.mark.asyncio
async def test_autofill_with_unknown_form_type(client, mock_ollama):
    # Unknown form type — no patterns in DB, AI still responds
    response = await client.post(
        "/pos/autofill/fill",
        json={"form_type": "unknown_form", "partial_data": {}},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_autofill_requires_form_type(client, mock_ollama):
    response = await client.post("/pos/autofill/fill", json={"partial_data": {}})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_autofill_requires_auth(no_auth_client):
    response = await no_auth_client.post(
        "/pos/autofill/fill",
        json={"form_type": "order", "partial_data": {}},
    )
    assert response.status_code == 401
