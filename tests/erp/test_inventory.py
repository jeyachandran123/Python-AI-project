"""Tests for ERP — Inventory feature (app/erp/inventory)."""

import pytest


@pytest.mark.asyncio
async def test_get_low_stock_returns_seeded_items(client):
    response = await client.get("/erp/inventory/low-stock?threshold=20")
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert isinstance(body["data"], list)
    assert len(body["data"]) > 0

    for item in body["data"]:
        assert item["CurrentStock"] < 20
        assert "Category" in item
        assert "ReorderLevel" in item


@pytest.mark.asyncio
async def test_get_low_stock_high_threshold_returns_more_items(client):
    response = await client.get("/erp/inventory/low-stock?threshold=1000")
    assert response.status_code == 200
    body = response.json()
    assert len(body["data"]) == 10


@pytest.mark.asyncio
async def test_suggest_reorder_with_low_stock_calls_ai(client, mock_ollama):
    response = await client.post(
        "/erp/inventory/suggest-reorder", json={"threshold": 20}
    )
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert body["suggestion"] == "MOCKED_AI_RESPONSE"
    assert body["item_count"] > 0


@pytest.mark.asyncio
async def test_suggest_reorder_no_low_stock_skips_ai(client, mock_ollama):
    response = await client.post(
        "/erp/inventory/suggest-reorder", json={"threshold": 0}
    )
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert "healthy" in body["suggestion"].lower()


@pytest.mark.asyncio
async def test_suggest_reorder_filters_by_category(client, mock_ollama):
    response = await client.post(
        "/erp/inventory/suggest-reorder",
        json={"threshold": 20, "category": "Groceries"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
