"""Tests for ERP — Invoice feature (app/erp/invoice)."""

import pytest


@pytest.mark.asyncio
async def test_generate_invoice_existing_order(client, mock_ollama):
    response = await client.post("/erp/invoice/generate", json={"order_id": 1})
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert body["suggestion"] == "MOCKED_AI_RESPONSE"
    assert body["order_id"] == 1


@pytest.mark.asyncio
async def test_generate_invoice_unknown_order_returns_404(client, mock_ollama):
    response = await client.post("/erp/invoice/generate", json={"order_id": 99999})
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_generate_invoice_requires_order_id(client, mock_ollama):
    response = await client.post("/erp/invoice/generate", json={})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_suggest_payment_terms(client, mock_ollama):
    response = await client.post(
        "/erp/invoice/suggest-terms",
        json={"customer_segment": "wholesale", "order_value": 75000},
    )
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert body["suggestion"] == "MOCKED_AI_RESPONSE"


@pytest.mark.asyncio
async def test_suggest_terms_standard_order(client, mock_ollama):
    response = await client.post(
        "/erp/invoice/suggest-terms",
        json={"customer_segment": "retail", "order_value": 5000},
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_invoice_requires_auth(no_auth_client):
    response = await no_auth_client.post("/erp/invoice/generate", json={"order_id": 1})
    assert response.status_code == 401
