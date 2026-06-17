import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_suggest_reorder_uses_low_stock_data(monkeypatch):
    def fake_query(sql, params=()):
        assert params == (20,)
        return [
            {
                "Category": "Grocery",
                "PriceRange": "under 1K",
                "CurrentStock": 4,
                "AvgMonthlySales": 50,
            }
        ]

    async def fake_ollama(prompt: str):
        assert "Grocery" in prompt
        return "1. Grocery - Reorder 100 units - HIGH"

    monkeypatch.setattr("app.erp.inventory.routes.query", fake_query)
    monkeypatch.setattr("app.erp.inventory.routes.ask_ollama", fake_ollama)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/v1/erp/inventory/suggest-reorder", json={"threshold": 20}
        )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["item_count"] == 1
    assert "HIGH" in body["suggestion"]


@pytest.mark.asyncio
async def test_get_low_stock_returns_data(monkeypatch):
    def fake_query(sql, params=()):
        assert params == (20,)
        return [{"Category": "Grocery", "CurrentStock": 4, "ReorderLevel": 20}]

    monkeypatch.setattr("app.erp.inventory.routes.query", fake_query)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/api/v1/erp/inventory/low-stock?threshold=20")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["data"][0]["Category"] == "Grocery"
