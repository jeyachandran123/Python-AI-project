"""Tests for ERP — Purchase Orders feature (app/erp/purchase_orders)."""

import pytest


@pytest.mark.asyncio
async def test_list_purchase_orders_returns_seeded_data(client):
    response = await client.get("/erp/purchase-orders/")
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert isinstance(body["data"], list)
    assert len(body["data"]) > 0

    order = body["data"][0]
    assert "Category" in order
    assert "Status" in order
    assert "OrderQuantity" in order


@pytest.mark.asyncio
async def test_list_purchase_orders_respects_limit(client):
    response = await client.get("/erp/purchase-orders/?limit=2")
    assert response.status_code == 200
    body = response.json()
    assert len(body["data"]) <= 2


@pytest.mark.asyncio
async def test_suggest_purchase_order_with_low_stock(client, mock_ollama):
    response = await client.post("/erp/purchase-orders/suggest", json={"threshold": 20})
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert body["suggestion"] == "MOCKED_AI_RESPONSE"
    assert "item_count" in body
    assert body["item_count"] > 0


@pytest.mark.asyncio
async def test_suggest_purchase_order_no_low_stock(client, mock_ollama):
    response = await client.post("/erp/purchase-orders/suggest", json={"threshold": 0})
    assert response.status_code == 200
    body = response.json()
    assert "sufficient" in body["suggestion"].lower()


@pytest.mark.asyncio
async def test_purchase_orders_requires_auth(no_auth_client):
    response = await no_auth_client.get("/erp/purchase-orders/")
    assert response.status_code == 401
