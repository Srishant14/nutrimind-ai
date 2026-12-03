"""Chat API endpoints — streaming and non-streaming."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
import uuid
from datetime import datetime

from app.schemas.models import ChatRequest, ChatResponse
from app.agents.orchestrator import process_query
from app.db.cloudant_client import create_document, get_document, query_documents, update_document
from app.core.granite_client import stream_text, get_integration_status

router = APIRouter()
CHAT_DB = "nutrimind_chats"
USERS_DB = "nutrimind_users"


async def _get_user_context(user_id: str) -> dict:
    """Fetch user profile for personalisation."""
    if not user_id or user_id == "anonymous":
        return {}
    doc = get_document(USERS_DB, user_id)
    return doc or {}


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Process a chat message through the multi-agent orchestrator."""
    user_context = await _get_user_context(request.user_id)

    result = await process_query(
        query=request.message,
        user_id=request.user_id,
        user_context=user_context,
    )

    # Persist conversation
    conv_id = request.conversation_id or str(uuid.uuid4())
    chat_doc = {
        "_id": conv_id,
        "conversation_id": conv_id,
        "user_id": request.user_id,
        "messages": [
            {"role": "user", "content": request.message, "timestamp": datetime.utcnow().isoformat()},
            {"role": "assistant", "content": result["response"], "timestamp": datetime.utcnow().isoformat()},
        ],
        "agent_used": result.get("agent_used", "unknown"),
        "created_at": datetime.utcnow().isoformat(),
    }

    # Append to existing conversation if continuing
    existing = get_document(CHAT_DB, conv_id)
    if existing and "messages" in existing:
        existing["messages"].extend(chat_doc["messages"])
        update_document(CHAT_DB, conv_id, existing)
    else:
        create_document(CHAT_DB, chat_doc)

    status = get_integration_status()

    return ChatResponse(
        conversation_id=conv_id,
        message=result["response"],
        sources=result.get("sources", []),
        agent_used=result.get("agent_used", "unknown"),
        is_demo=status["demo_mode"],
    )


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Stream a chat response using IBM Granite streaming."""
    user_context = await _get_user_context(request.user_id)

    # For streaming, build a prompt directly
    from app.agents.orchestrator import classify_intent
    intent = classify_intent(request.message)

    system_prompt = (
        "You are NutriMind AI, an expert nutrition assistant specializing in Indian foods and dietary patterns. "
        "Provide accurate, helpful nutrition guidance. Never diagnose medical conditions or prescribe medications.\n\n"
    )

    if user_context:
        system_prompt += (
            f"User profile: {user_context.get('name', 'User')}, "
            f"Goal: {user_context.get('fitness_goal', 'general health')}, "
            f"Diet: {user_context.get('diet_preference', 'not specified')}.\n\n"
        )

    prompt = system_prompt + f"User: {request.message}\n\nAssistant:"

    async def generate():
        async for chunk in stream_text(prompt):
            yield f"data: {chunk}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.get("/chat/history/{user_id}")
async def get_chat_history(user_id: str, limit: int = 10):
    """Get recent chat history for a user."""
    docs = query_documents(CHAT_DB, {"user_id": user_id}, limit=limit)
    return {"conversations": docs}
