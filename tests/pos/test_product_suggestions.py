"""Tests for POS — Product Suggestions feature (app/pos/product_suggestions)."""

import pytest


@pytest.mark.asyncio
async def test_suggest_products_new_customer(client, mock_ollama):
    response = await client.post(
        "/pos/product-suggestions/suggest",
        json={"customer_id": 999, "current_cart": []},
    )
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert body["suggestion"] == "MOCKED_AI_RESPONSE"
    assert body["source"] == "local-ai"


@pytest.mark.asyncio
async def test_suggest_products_existing_customer_with_cart(client, mock_ollama):
    response = await client.post(
        "/pos/product-suggestions/suggest",
        json={"customer_id": 1, "current_cart": [1, 2]},
    )
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert body["suggestion"] == "MOCKED_AI_RESPONSE"


@pytest.mark.asyncio
async def test_suggest_products_requires_customer_id(client, mock_ollama):
    response = await client.post(
        "/pos/product-suggestions/suggest", json={"current_cart": []}
    )
    assert response.status_code == 422
