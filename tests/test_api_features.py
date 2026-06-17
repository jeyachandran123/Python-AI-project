import pytest
from httpx import ASGITransport, AsyncClient

from app.anonymizer import anonymize_customer, anonymize_invoice, anonymize_product
from app.main import app
from app.security import _is_public_path
from app.shared.responses import error, success


async def _client():
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.mark.asyncio
async def test_root_health_and_metrics(monkeypatch):
    async def ollama_ok():
        return True

    async def models():
        return ["mistral"]

    monkeypatch.setattr("app.health.routes.is_ollama_running", ollama_ok)
    monkeypatch.setattr("app.health.routes.list_models", models)
    monkeypatch.setattr("app.health.routes.test_connection", lambda: True)

    async with await _client() as client:
        root = await client.get("/")
        health = await client.get("/api/v1/health/")
        ping = await client.get("/api/v1/health/ping")
        metrics = await client.get("/metrics")

    assert root.status_code == 200
    assert root.json()["api_version"] == "v1"
    assert health.json()["status"] == "ok"
    assert ping.json() == {"ping": "pong"}
    assert metrics.status_code == 200


@pytest.mark.asyncio
async def test_pos_autofill_billing_and_customer_routes(monkeypatch):
    async def fake_ollama(prompt: str):
        return "AI result"

    monkeypatch.setattr("app.pos.autofill.routes.ask_ollama", fake_ollama)
    monkeypatch.setattr("app.pos.billing_history.routes.ask_ollama", fake_ollama)
    monkeypatch.setattr("app.pos.customer_insights.routes.ask_ollama", fake_ollama)

    monkeypatch.setattr(
        "app.pos.autofill.routes.query",
        lambda sql, params=(): [
            {"FormType": "order", "FieldName": "gst", "CommonValue": "18", "Frequency": 5}
        ],
    )
    monkeypatch.setattr(
        "app.pos.billing_history.routes.query",
        lambda sql, params=(): [
            {
                "OrderDate": "2026-01-01",
                "ItemCount": 2,
                "Category": "Grocery",
                "TotalQty": 3,
                "OrderCount": 2,
                "Month": 1,
            }
        ],
    )
    monkeypatch.setattr(
        "app.pos.customer_insights.routes.query",
        lambda sql, params=(): [
            {
                "Segment": "retail",
                "Region": "south",
                "TotalOrders": 4,
                "AvgOrderValue": 5000,
                "DaysSinceLastOrder": 10,
                "Category": "Grocery",
                "PurchaseCount": 8,
                "AvgQty": 2,
                "Month": 1,
            }
        ],
    )

    async with await _client() as client:
        autofill = await client.post(
            "/api/v1/pos/autofill/fill",
            json={"form_type": "order", "partial_data": {"customer": "x"}},
        )
        history = await client.get("/api/v1/pos/billing-history/1")
        summary = await client.post(
            "/api/v1/pos/billing-history/summarise",
            json={"customer_id": 1, "months": 3},
        )
        profile = await client.post(
            "/api/v1/pos/customer-insights/profile", json={"customer_id": 1}
        )
        segment = await client.post(
            "/api/v1/pos/customer-insights/segment-analysis",
            json={"segment": "retail"},
        )

    assert autofill.status_code == 200
    assert history.json()["status"] == "success"
    assert summary.json()["suggestion"] == "AI result"
    assert profile.json()["suggestion"] == "AI result"
    assert segment.json()["suggestion"] == "AI result"


@pytest.mark.asyncio
async def test_erp_invoice_sales_purchase_and_chatbot_routes(monkeypatch):
    async def fake_ollama(prompt: str, model=None):
        return "AI result"

    modules = [
        "app.erp.invoice.routes",
        "app.erp.sales_forecast.routes",
        "app.erp.purchase_orders.routes",
        "app.erp.chatbot.routes",
    ]
    for module in modules:
        monkeypatch.setattr(f"{module}.ask_ollama", fake_ollama)

    monkeypatch.setattr(
        "app.erp.invoice.routes.query",
        lambda sql, params=(): [
            {
                "OrderDate": "2026-01-01",
                "PaymentTerms": "Net 30",
                "GSTRate": 18,
                "OrderType": "standard",
                "ItemCount": 3,
                "SubTotal": 12000,
            }
        ],
    )
    monkeypatch.setattr(
        "app.erp.sales_forecast.routes.query",
        lambda sql, params=(): [
            {"Category": "Grocery", "Month": 1, "Year": 2026, "OrderCount": 4, "TotalQty": 20}
        ],
    )
    monkeypatch.setattr(
        "app.erp.purchase_orders.routes.query",
        lambda sql, params=(): [
            {
                "OrderDate": "2026-01-01",
                "Status": "Open",
                "ExpectedDelivery": "2026-01-05",
                "Category": "Grocery",
                "OrderQuantity": 50,
                "CurrentStock": 3,
                "AvgMonthlySales": 40,
                "LastOrderQty": 50,
            }
        ],
    )

    async with await _client() as client:
        invoice = await client.post("/api/v1/erp/invoice/generate", json={"order_id": 1})
        terms = await client.post(
            "/api/v1/erp/invoice/suggest-terms",
            json={"customer_segment": "retail", "order_value": 5000},
        )
        forecast = await client.post(
            "/api/v1/erp/sales-forecast/predict", json={"period": "next_month"}
        )
        trends = await client.get("/api/v1/erp/sales-forecast/trends")
        orders = await client.get("/api/v1/erp/purchase-orders/")
        purchase = await client.post(
            "/api/v1/erp/purchase-orders/suggest", json={"threshold": 20}
        )
        chat = await client.post(
            "/api/v1/erp/chatbot/chat", json={"prompt": "stock status?"}
        )

    assert invoice.json()["order_id"] == 1
    assert terms.json()["suggestion"] == "AI result"
    assert forecast.json()["suggestion"] == "AI result"
    assert trends.json()["status"] == "success"
    assert orders.json()["status"] == "success"
    assert purchase.json()["item_count"] == 1
    assert chat.json()["reply"] == "AI result"


def test_utility_helpers():
    assert anonymize_product({"category": "Grocery", "price": 1200})["price_range"]
    assert anonymize_customer({"avg_order_value": 7500})["avg_order_value_range"]
    assert anonymize_invoice({"total": 120000})["total_range"].startswith("above")
    assert success({"ok": True})["status"] == "success"
    assert error("bad")["status"] == "error"
    assert _is_public_path("/api/v1/health/ping") is True
    assert _is_public_path("/api/v1/erp/invoice/generate") is False
