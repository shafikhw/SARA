"""Session memory — per-chat message history kept in memory only."""

from __future__ import annotations
from typing import Optional

# In-memory store: chat_id → list of message dicts (OpenAI format)
_sessions: dict[str, list[dict]] = {}


def get_messages(chat_id: str) -> list[dict]:
    """Get all messages for a chat session."""
    return _sessions.get(chat_id, [])


def add_message(chat_id: str, role: str, content: str):
    """Add a message to the session."""
    if chat_id not in _sessions:
        _sessions[chat_id] = []
    _sessions[chat_id].append({"role": role, "content": content})


def get_message_count(chat_id: str) -> int:
    """Get the number of messages in a session."""
    return len(_sessions.get(chat_id, []))


def clear_session(chat_id: str):
    """Clear a session's messages."""
    _sessions.pop(chat_id, None)


def session_exists(chat_id: str) -> bool:
    """Check if a session exists in memory."""
    return chat_id in _sessions


def load_session_from_messages(chat_id: str, messages: list[dict]):
    """Load a session from stored messages (for continuing old chats)."""
    _sessions[chat_id] = [
        {"role": msg["role"], "content": msg["content"]}
        for msg in messages
        if msg["role"] in ("user", "assistant")
    ]
