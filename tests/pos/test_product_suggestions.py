import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_suggest_products_returns_ai_suggestions(monkeypatch):
    calls = []

    def fake_query(sql, params=()):
        calls.append((sql, params))
        if "FROM OrderItems" in sql:
            return [{"Category": "Grocery", "PurchaseCount": 5}]
        return [{"Category": "Snacks", "PriceRange": "under 1K"}]

    async def fake_ollama(prompt: str):
        assert "Grocery" in prompt
        return "1. Snacks - Common add-on\n2. Oil - Regular need\n3. Soap - Household item"

    monkeypatch.setattr("app.pos.product_suggestions.routes.query", fake_query)
    monkeypatch.setattr("app.pos.product_suggestions.routes.ask_ollama", fake_ollama)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/v1/pos/product-suggestions/suggest",
            json={"customer_id": 1, "current_cart": [101]},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert "Snacks" in body["suggestion"]
    assert len(calls) == 2
