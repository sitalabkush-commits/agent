"""Scheduled Lambda — runs on two EventBridge triggers:

  1. cron(0 2 * * ? *) UTC = 07:30 IST daily → proactive morning check
  2. rate(5 minutes) → dispatch due reminders

Both scans are cheap: we only read users that have reminders due or have
proactive enabled. Proactive NEVER executes a hand — it only suggests.
"""
from __future__ import annotations

import datetime as dt
import json
import uuid

from common import config, dates, db, logging_utils


def _all_users() -> list[str]:
    """Scan the table for PROFILE#self items. Small table, scan is fine."""
    tbl = db._tbl()
    users: list[str] = []
    kwargs = {
        "FilterExpression": "sk = :sk",
        "ExpressionAttributeValues": {":sk": "PROFILE#self"},
        "ProjectionExpression": "pk",
    }
    while True:
        r = tbl.scan(**kwargs)
        for item in r.get("Items", []):
            pk = item["pk"]
            if pk.startswith("USER#"):
                users.append(pk[len("USER#"):])
        if "LastEvaluatedKey" not in r:
            break
        kwargs["ExclusiveStartKey"] = r["LastEvaluatedKey"]
    return users


def _due_reminders() -> list[dict]:
    """Scan for REMINDER# items where when_iso is in the past and not done."""
    now = dates.now_ist().isoformat()
    tbl = db._tbl()
    out: list[dict] = []
    kwargs = {
        "FilterExpression": "begins_with(sk, :p) AND done = :f AND when_iso <= :now",
        "ExpressionAttributeValues": {":p": "REMINDER#", ":f": False, ":now": now},
    }
    while True:
        r = tbl.scan(**kwargs)
        out.extend(r.get("Items", []))
        if "LastEvaluatedKey" not in r:
            break
        kwargs["ExclusiveStartKey"] = r["LastEvaluatedKey"]
    return out


def _dispatch_reminders(event, context) -> dict:
    due = _due_reminders()
    sent = 0
    for rem in due:
        pk = rem["pk"]
        user_sub = pk[len("USER#"):]
        what = rem.get("what", "")
        # Write a chat message the user will see
        db.put_message(
            user_sub,
            f"rem-{uuid.uuid4().hex[:8]}",
            {"role": "assistant", "content": f"Reminder: {what}", "source": "reminder"},
        )
        # Mark done (or roll to next occurrence for recurring)
        recurrence = rem.get("recurrence", "once")
        tbl = db._tbl()
        if recurrence == "once":
            tbl.update_item(
                Key={"pk": pk, "sk": rem["sk"]},
                UpdateExpression="SET done = :t",
                ExpressionAttributeValues={":t": True},
            )
        else:
            delta = {"daily": 1, "weekly": 7, "monthly": 30}.get(recurrence, 0)
            if delta:
                try:
                    next_day = dates.add_days(rem["when_iso"], delta)
                except Exception:
                    next_day = dates.add_days(dates.today_ist_str(), delta)
                tbl.update_item(
                    Key={"pk": pk, "sk": rem["sk"]},
                    UpdateExpression="SET when_iso = :w",
                    ExpressionAttributeValues={":w": next_day},
                )
        sent += 1
    logging_utils.log("scheduled.reminders", due=len(due), sent=sent)
    return {"reminders_sent": sent}


def _proactive_morning(event, context) -> dict:
    """For each user with proactive_enabled, write a suggestion message.

    Suggestion content is built from LOCAL data only — no DeepSeek call here
    (to keep costs down). If you want the model to word it, do a single
    DeepSeek call per user and put the result in the message.
    """
    users = _all_users()
    suggestions = 0
    for user_sub in users:
        profile = db.get_profile(user_sub) or {}
        if not profile.get("proactive_enabled", True):
            continue

        # Count reminders due today
        today = dates.today_ist_str()
        tbl = db._tbl()
        r = tbl.query(
            KeyConditionExpression="pk = :pk AND begins_with(sk, :p)",
            ExpressionAttributeValues={":pk": db.pk(user_sub), ":p": f"REMINDER#{today}"},
            Limit=20,
        )
        due_today = r.get("Items", [])

        if not due_today:
            continue

        lines = [f"- {x.get('what', '')} (at {x.get('when_iso', '')})" for x in due_today[:5]]
        text = (
            f"Good morning. You have {len(due_today)} reminder"
            f"{'s' if len(due_today) != 1 else ''} for today:\n"
            + "\n".join(lines)
            + "\n\nShall I help with any of these? Just ask."
        )
        db.put_message(
            user_sub,
            f"proactive-{uuid.uuid4().hex[:8]}",
            {"role": "assistant", "content": text, "source": "proactive"},
        )
        suggestions += 1

    logging_utils.log("scheduled.proactive", users=len(users), suggestions=suggestions)
    return {"suggestions": suggestions}


def handler(event, context):  # noqa: ANN001
    # EventBridge schedules arrive with `source == "aws.events"` and a `detail-type`.
    # We distinguish them by the `detail-type` text.
    detail_type = (event or {}).get("detail-type", "")

    if "EveryFiveMin" in detail_type or "reminders" in detail_type.lower():
        return _dispatch_reminders(event, context)
    if "MorningRun" in detail_type or "morning" in detail_type.lower():
        return _proactive_morning(event, context)

    # Fallback: run both (useful for manual testing)
    return {**_dispatch_reminders(event, context), **_proactive_morning(event, context)}
