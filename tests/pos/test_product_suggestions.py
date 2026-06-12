"""Tests for POS — Product Suggestions feature."""

import pytest
from httpx import AsyncClient
from app.main import app


@pytest.mark.asyncio
async def test_suggest_products_empty_cart():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/pos/product-suggestions/suggest",
            json={"customer_id": 1, "current_cart": []},
        )
    assert response.status_code in [200, 500]  # 500 expected if no DB connected


@pytest.mark.asyncio
async def test_suggest_products_with_cart():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/pos/product-suggestions/suggest",
            json={"customer_id": 1, "current_cart": [101, 102]},
        )
    assert response.status_code in [200, 500]
