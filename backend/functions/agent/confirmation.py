"""Confirmation storage + preview generation."""
from __future__ import annotations

import time
import uuid

from common import db, errors, schemas
from tool_router import CallContext, preview_for


def create_pending(user_sub: str, tool_name: str, args: dict) -> dict:
    """Persist a pending call and return its preview."""
    call_id = uuid.uuid4().hex
    preview = preview_for(tool_name, args)
    db.put_pending(
        user_sub,
        call_id,
        {
            "tool": tool_name,
            "args": args,
            "preview": preview,
            "created_at": int(time.time()),
            "ttl": int(time.time()) + 15 * 60,
        },
    )
    return {
        "call_id": call_id,
        "tool": tool_name,
        "args": args,
        "preview": preview,
    }


def resolve_pending(user_sub: str, call_id: str, decision: str) -> dict | None:
    """Pop the pending call. Returns the stored record, or None if missing."""
    rec = db.get_pending(user_sub, call_id)
    if not rec:
        return None
    db.delete_pending(user_sub, call_id)
    if decision not in ("yes", "no"):
        raise errors.ValidationError(f"decision must be yes or no, got {decision!r}")
    rec["decision"] = decision
    return rec
