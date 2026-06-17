"""Tests for POS — Customer Insights feature (app/pos/customer_insights)."""

import pytest


@pytest.mark.asyncio
async def test_customer_profile_existing_customer(client, mock_ollama):
    response = await client.post(
        "/pos/customer-insights/profile", json={"customer_id": 1}
    )
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert body["suggestion"] == "MOCKED_AI_RESPONSE"


@pytest.mark.asyncio
async def test_customer_profile_unknown_customer(client, mock_ollama):
    # Customer with no orders — AI still responds with "no data" message
    response = await client.post(
        "/pos/customer-insights/profile", json={"customer_id": 99999}
    )
    assert response.status_code == 200
    body = response.json()
    assert "no data" in body["suggestion"].lower()


@pytest.mark.asyncio
async def test_customer_profile_requires_customer_id(client, mock_ollama):
    response = await client.post("/pos/customer-insights/profile", json={})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_segment_analysis_retail(client, mock_ollama):
    response = await client.post(
        "/pos/customer-insights/segment-analysis", json={"segment": "retail"}
    )
    assert response.status_code == 200

    body = response.json()
    assert body["status"] == "success"
    assert body["suggestion"] == "MOCKED_AI_RESPONSE"


@pytest.mark.asyncio
async def test_segment_analysis_wholesale(client, mock_ollama):
    response = await client.post(
        "/pos/customer-insights/segment-analysis", json={"segment": "wholesale"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"


@pytest.mark.asyncio
async def test_customer_insights_requires_auth(no_auth_client):
    response = await no_auth_client.post(
        "/pos/customer-insights/profile", json={"customer_id": 1}
    )
    assert response.status_code == 401
