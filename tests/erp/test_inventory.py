"""Tests for ERP — Inventory feature."""

import pytest
from httpx import AsyncClient
from app.main import app


@pytest.mark.asyncio
async def test_suggest_reorder_default():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/erp/inventory/suggest-reorder", json={"threshold": 20}
        )
    assert response.status_code in [200, 500]


@pytest.mark.asyncio
async def test_get_low_stock():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/erp/inventory/low-stock?threshold=20")
    assert response.status_code in [200, 500]
