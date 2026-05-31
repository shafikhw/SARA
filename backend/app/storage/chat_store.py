"""Chat storage CRUD operations using SQLite."""

import json
from datetime import datetime, timezone
from app.storage.database import get_db
from app.storage.models import ChatSummary, ChatDetail, Message


async def ensure_chat_exists(chat_id: str, title: str = "New Chat"):
    """Create a chat record if it doesn't exist."""
    db = await get_db()
    try:
        now = datetime.now(timezone.utc).isoformat()
        await db.execute(
            """INSERT OR IGNORE INTO chats (id, title, created_at, updated_at)
               VALUES (?, ?, ?, ?)""",
            (chat_id, title, now, now),
        )
        await db.commit()
    finally:
        await db.close()


async def update_chat_title(chat_id: str, title: str):
    """Update a chat's title."""
    db = await get_db()
    try:
        now = datetime.now(timezone.utc).isoformat()
        await db.execute(
            "UPDATE chats SET title = ?, updated_at = ? WHERE id = ?",
            (title, now, chat_id),
        )
        await db.commit()
    finally:
        await db.close()


async def touch_chat(chat_id: str):
    """Update the chat's updated_at timestamp."""
    db = await get_db()
    try:
        now = datetime.now(timezone.utc).isoformat()
        await db.execute(
            "UPDATE chats SET updated_at = ? WHERE id = ?",
            (now, chat_id),
        )
        await db.commit()
    finally:
        await db.close()


async def save_message(message: Message):
    """Save a message to the database."""
    db = await get_db()
    try:
        await db.execute(
            """INSERT INTO messages 
               (id, chat_id, role, content, timestamp, confidence_score, 
                confidence_reason, sources, tool_events, reasoning_summary,
                latent_reasoning, response_mode, hazard_type)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                message.id,
                message.chat_id,
                message.role,
                message.content,
                message.timestamp,
                message.confidence.score if message.confidence else None,
                message.confidence.reason if message.confidence else None,
                json.dumps([s.model_dump() for s in message.sources]) if message.sources else None,
                json.dumps([t.model_dump() for t in message.tool_events]) if message.tool_events else None,
                json.dumps(message.reasoning_summary.model_dump()) if message.reasoning_summary else None,
                json.dumps(message.latent_reasoning.model_dump()) if message.latent_reasoning else None,
                message.response_mode,
                message.hazard_type,
            ),
        )
        await db.commit()
        await touch_chat(message.chat_id)
    finally:
        await db.close()


async def list_chats() -> list[ChatSummary]:
    """List all chats, most recent first."""
    db = await get_db()
    try:
        cursor = await db.execute(
            """SELECT c.id, c.title, c.created_at, c.updated_at,
                      COUNT(m.id) as message_count
               FROM chats c
               LEFT JOIN messages m ON m.chat_id = c.id
               GROUP BY c.id
               ORDER BY c.updated_at DESC"""
        )
        rows = await cursor.fetchall()
        return [
            ChatSummary(
                id=row["id"],
                title=row["title"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                message_count=row["message_count"],
            )
            for row in rows
        ]
    finally:
        await db.close()


async def get_chat(chat_id: str) -> ChatDetail | None:
    """Get a full chat with all messages."""
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM chats WHERE id = ?", (chat_id,)
        )
        chat_row = await cursor.fetchone()
        if not chat_row:
            return None

        cursor = await db.execute(
            "SELECT * FROM messages WHERE chat_id = ? ORDER BY timestamp ASC",
            (chat_id,),
        )
        msg_rows = await cursor.fetchall()

        messages = []
        for row in msg_rows:
            from app.storage.models import ConfidenceScore, Source, ToolEvent, ReasoningSummary, LatentReasoningArtifact

            confidence = None
            if row["confidence_score"] is not None:
                confidence = ConfidenceScore(
                    score=row["confidence_score"],
                    reason=row["confidence_reason"] or "",
                )

            sources = []
            if row["sources"]:
                sources = [Source(**s) for s in json.loads(row["sources"])]

            tool_events = []
            if row["tool_events"]:
                tool_events = [ToolEvent(**t) for t in json.loads(row["tool_events"])]

            reasoning = None
            if row["reasoning_summary"]:
                reasoning = ReasoningSummary(**json.loads(row["reasoning_summary"]))

            latent = None
            try:
                latent_raw = row["latent_reasoning"]
                if latent_raw:
                    latent = LatentReasoningArtifact(**json.loads(latent_raw))
            except (KeyError, json.JSONDecodeError):
                pass

            messages.append(
                Message(
                    id=row["id"],
                    chat_id=row["chat_id"],
                    role=row["role"],
                    content=row["content"],
                    timestamp=row["timestamp"],
                    confidence=confidence,
                    sources=sources,
                    tool_events=tool_events,
                    reasoning_summary=reasoning,
                    latent_reasoning=latent,
                    response_mode=row["response_mode"] or "",
                    hazard_type=row["hazard_type"] or "",
                )
            )

        return ChatDetail(
            id=chat_row["id"],
            title=chat_row["title"],
            created_at=chat_row["created_at"],
            updated_at=chat_row["updated_at"],
            messages=messages,
        )
    finally:
        await db.close()


async def delete_chat(chat_id: str):
    """Delete a chat and its messages."""
    db = await get_db()
    try:
        await db.execute("DELETE FROM messages WHERE chat_id = ?", (chat_id,))
        await db.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
        await db.commit()
    finally:
        await db.close()


async def export_chat(chat_id: str) -> dict | None:
    """Export a chat as a JSON-serializable dict."""
    chat = await get_chat(chat_id)
    if not chat:
        return None
    return chat.model_dump()
