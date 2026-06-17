"""Tests for ERP — Chatbot feature (app/erp/chatbot)."""

import pytest


@pytest.mark.asyncio
async def test_chat_returns_ai_response(client, mock_ollama):
    response = await client.post(
        "/erp/chatbot/chat",
        json={"prompt": "What is the current stock level for groceries?"},
    )
    assert response.status_code == 200

    body = response.json()
    assert body["reply"] == "MOCKED_AI_RESPONSE"
    assert body["source"] == "local-ai"


@pytest.mark.asyncio
async def test_chat_with_conversation_id(client, mock_ollama):
    response = await client.post(
        "/erp/chatbot/chat",
        json={
            "prompt": "How do I generate an invoice?",
            "conversation_id": "session-abc-123",
            "context": "User is in the invoice module",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "MOCKED_AI_RESPONSE"
    assert body["conversation_id"] == "session-abc-123"


@pytest.mark.asyncio
async def test_chat_requires_prompt(client, mock_ollama):
    response = await client.post("/erp/chatbot/chat", json={})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_chat_without_auth_returns_401(no_auth_client):
    response = await no_auth_client.post("/erp/chatbot/chat", json={"prompt": "Hello"})
    assert response.status_code == 401
