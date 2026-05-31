"""REST API endpoints for chat history management."""

from __future__ import annotations
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from app.storage import chat_store
from app.memory import session_memory

router = APIRouter()


@router.get("/api/chats")
async def list_chats():
    """List all saved chats, most recent first."""
    chats = await chat_store.list_chats()
    return [c.model_dump() for c in chats]


@router.get("/api/chats/{chat_id}")
async def get_chat(chat_id: str):
    """Get full chat details with all messages."""
    chat = await chat_store.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return chat.model_dump()


@router.delete("/api/chats/{chat_id}")
async def delete_chat(chat_id: str):
    """Delete a chat and its messages."""
    await chat_store.delete_chat(chat_id)
    session_memory.clear_session(chat_id)
    return {"status": "deleted", "chat_id": chat_id}


@router.get("/api/chats/{chat_id}/export")
async def export_chat(chat_id: str):
    """Export a complete chat as JSON."""
    data = await chat_store.export_chat(chat_id)
    if not data:
        raise HTTPException(status_code=404, detail="Chat not found")
    return JSONResponse(content=data)


@router.post("/api/chats/{chat_id}/continue")
async def continue_chat(chat_id: str):
    """
    Load an old chat into session memory so the user can continue it.
    Returns the chat data.
    """
    chat = await chat_store.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    # Load messages into session memory
    messages = [
        {"role": msg.role, "content": msg.content}
        for msg in chat.messages
    ]
    session_memory.load_session_from_messages(chat_id, messages)

    return chat.model_dump()
