"""Tests for POS — Billing History feature (app/pos/billing_history)."""

import pytest


@pytest.mark.asyncio
async def test_get_billing_history_existing_customer(client):
    response = await client.get("/pos/billing-history/1")
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert len(body["data"]) > 0


@pytest.mark.asyncio
async def test_get_billing_history_unknown_customer_returns_404(client):
    response = await client.get("/pos/billing-history/99999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_summarise_billing_with_history(client, mock_ollama):
    response = await client.post(
        "/pos/billing-history/summarise", json={"customer_id": 1, "months": 6}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["suggestion"] == "MOCKED_AI_RESPONSE"


@pytest.mark.asyncio
async def test_summarise_billing_unknown_customer_skips_ai(client, mock_ollama):
    response = await client.post(
        "/pos/billing-history/summarise", json={"customer_id": 99999, "months": 6}
    )
    assert response.status_code == 200
    body = response.json()
    assert "no billing history" in body["suggestion"].lower()
