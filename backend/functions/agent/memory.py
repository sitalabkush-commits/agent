"""Per-user long-term memory.

The agent can call `remember(text)` and `forget(memory_id)` as internal tools
exposed to the model (they are wired as functions in the agent loop, not in
the hands package, because they touch the DB directly).
"""
from __future__ import annotations

import uuid

from common import db, validation

MAX_MEMORY_CHARS = 400
MAX_MEMORIES_PER_USER = 200


def remember(user_sub: str, text: str, tags: list[str] | None = None) -> dict:
    text = validation.trim_str(text, MAX_MEMORY_CHARS).strip()
    if not text:
        raise ValueError("memory text is empty")
    existing = db.list_memory(user_sub)
    if len(existing) >= MAX_MEMORIES_PER_USER:
        raise ValueError("memory limit reached; delete some entries first")
    mid = uuid.uuid4().hex[:12]
    db.put_memory(user_sub, mid, text, tags or [])
    return {"memory_id": mid, "text": text}


def forget(user_sub: str, memory_id: str) -> dict:
    db.delete_memory(user_sub, memory_id)
    return {"deleted": memory_id}


def list_all(user_sub: str) -> list[dict]:
    return db.list_memory(user_sub)


def recall_block(user_sub: str, limit: int = 20) -> str:
    """Build a short prompt block summarising memories for the system prompt."""
    items = db.list_memory(user_sub)[:limit]
    if not items:
        return ""
    lines = [f"- {m.get('text', '')}" for m in items]
    return "Things you already know about this user (use if relevant, don't repeat verbatim):\n" + "\n".join(lines)
