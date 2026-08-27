"""
ERP - Chatbot Feature
A conversational AI chatbot for ERP users.
Send a prompt, get an AI response - just like ChatGPT but runs locally.
Endpoint: POST /erp/chatbot/chat
"""

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.ollama_client import ask_ollama
from app.rate_limit import AI_RATE_LIMIT, limiter
from app.shared.exceptions import AIServiceException, OllamaUnavailableException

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
    prompt: str = Field(min_length=1, max_length=4_000)
    conversation_id: str | None = Field(default=None, max_length=128)
    context: str | None = Field(default=None, max_length=8_000)


# Response model
class ChatResponse(BaseModel):
    reply: str
    conversation_id: str | None = None
    source: str = "local-ai"


@router.post("/chat", response_model=ChatResponse)
@limiter.limit(AI_RATE_LIMIT)
async def chat(req: ChatRequest, request: Request):
    try:
        context_line = f"Current context: {req.context}" if req.context else ""
        full_prompt = (
            f"{ERP_SYSTEM_PROMPT}\n\n{context_line}\n\nUser: {req.prompt}\n\nAssistant:"
        )

        reply = await ask_ollama(full_prompt, "llama3.2")

        return ChatResponse(
            reply=reply, conversation_id=req.conversation_id, source="local-ai"
        )

    except AIServiceException:
        raise
    except (TypeError, ValueError):
        raise OllamaUnavailableException() from None
