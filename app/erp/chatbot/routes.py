"""
ERP - Chatbot Feature
A conversational AI chatbot for ERP users.
Send a prompt, get an AI response - just like ChatGPT but runs locally.
Endpoint: POST /erp/chatbot/chat
"""

from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from app.ollama_client import ask_ollama
from app.shared.exceptions import OllamaUnavailableException

router = APIRouter(prefix="/chatbot", tags=["ERP - Chatbot"])

# System prompt - defines chatbot behaviour
ERP_SYSTEM_PROMPT = (
    "You are a helpful ERP business assistant. "
    "You help staff with questions about inventory, orders, invoices, "
    "suppliers, sales reports, and general business operations. "
    "Always give clear, concise, and practical answers. "
    "If you do not know something, say so honestly."
)


# Request model
class ChatRequest(BaseModel):
    prompt: str
    conversation_id: Optional[str] = None
    context: Optional[str] = None


# Response model
class ChatResponse(BaseModel):
    reply: str
    conversation_id: Optional[str] = None
    source: str = "local-ai"


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    try:
        context_line = f"Current context: {req.context}" if req.context else ""
        full_prompt = (
            f"{ERP_SYSTEM_PROMPT}\n\n{context_line}\n\nUser: {req.prompt}\n\nAssistant:"
        )

        reply = await ask_ollama(full_prompt, "llama3.2")

        return ChatResponse(
            reply=reply, conversation_id=req.conversation_id, source="local-ai"
        )

    except Exception as e:
        raise OllamaUnavailableException()
