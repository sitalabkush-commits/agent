"""Reminders hand — persist scheduled reminders.

The scheduled Lambda picks these up from DynamoDB every 5 minutes and notifies
the user (chat message + optional Telegram/WhatsApp push).
"""
from __future__ import annotations

import time
import uuid

from common import db, errors, validation


def create(args: dict, ctx) -> dict:
    when_iso = args["when_iso"]
    what = args["what"]
    recurrence = args.get("recurrence", "once")

    rid = uuid.uuid4().hex[:12]
    db.put_global_link("reminder", rid, ctx.user_sub)
    # Store the reminder under the user's partition, indexed by time
    db._tbl().put_item(Item={
        "pk": db.pk(ctx.user_sub),
        "sk": f"REMINDER#{when_iso}#{rid}",
        "reminder_id": rid,
        "when_iso": when_iso,
        "what": what,
        "recurrence": recurrence,
        "created_at": int(time.time()),
        "done": False,
    })
    return {"ok": True, "reminder_id": rid, "when_iso": when_iso, "recurrence": recurrence}


def preview(args: dict) -> dict:
    return {
        "en": f"Set a reminder for {args.get('when_iso', '')}: {args.get('what', '')}",
    }
