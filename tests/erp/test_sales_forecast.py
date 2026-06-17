"""Tests for ERP — Sales Forecast feature (app/erp/sales_forecast)."""

import pytest


@pytest.mark.asyncio
async def test_get_trends_returns_seeded_data(client):
    response = await client.get("/erp/sales-forecast/trends")
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert isinstance(body["data"], list)
    assert len(body["data"]) > 0

    row = body["data"][0]
    assert "Category" in row
    assert "Month" in row
    assert "OrderCount" in row
    assert "TotalQty" in row


@pytest.mark.asyncio
async def test_get_trends_custom_months(client):
    response = await client.get("/erp/sales-forecast/trends?months=3")
    assert response.status_code == 200
    body = response.json()
    assert "3 months" in body["message"]


@pytest.mark.asyncio
async def test_predict_sales_calls_ai(client, mock_ollama):
    response = await client.post(
        "/erp/sales-forecast/predict", json={"period": "next_month"}
    )
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert body["suggestion"] == "MOCKED_AI_RESPONSE"


@pytest.mark.asyncio
async def test_predict_sales_with_category_filter(client, mock_ollama):
    response = await client.post(
        "/erp/sales-forecast/predict",
        json={"period": "next_quarter", "category": "Groceries"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"


@pytest.mark.asyncio
async def test_forecast_requires_auth(no_auth_client):
    response = await no_auth_client.post(
        "/erp/sales-forecast/predict", json={"period": "next_month"}
    )
    assert response.status_code == 401
