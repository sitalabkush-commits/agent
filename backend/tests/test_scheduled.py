"""Tests for the scheduled Lambda — reminders and proactive."""
import time
from datetime import datetime, timedelta

import pytest
from moto import mock_aws

from conftest import load_app

scheduled_app = load_app("scheduled")
from common import db, dates


def _seed_user_with_reminder(user_sub: str, when_iso: str, what: str, recurrence: str = "once"):
    db.put_profile(user_sub, {"sub": user_sub, "email": "x@y.com", "proactive_enabled": True})
    db._tbl().put_item(Item={
        "pk": db.pk(user_sub),
        "sk": f"REMINDER#{when_iso}#r1",
        "reminder_id": "r1",
        "when_iso": when_iso,
        "what": what,
        "recurrence": recurrence,
        "created_at": int(time.time()),
        "done": False,
    })


def test_dispatch_due_reminder(ddb):
    past = (dates.now_ist() - timedelta(hours=1)).isoformat()
    _seed_user_with_reminder("u1", past, "Pay Rahim")
    result = scheduled_app._dispatch_reminders({}, None)
    assert result["reminders_sent"] == 1
    msgs = db.list_messages("u1")
    assert any("Pay Rahim" in m.get("content", "") for m in msgs)
    # Marked done
    tbl = db._tbl()
    items = tbl.query(
        KeyConditionExpression="pk = :pk AND begins_with(sk, :p)",
        ExpressionAttributeValues={":pk": db.pk("u1"), ":p": "REMINDER#"},
    )["Items"]
    assert items[0]["done"] is True


def test_dispatch_recurring_rolls_forward(ddb):
    past = (dates.now_ist() - timedelta(hours=1)).isoformat()
    _seed_user_with_reminder("u1", past, "Weekly call", recurrence="weekly")
    scheduled_app._dispatch_reminders({}, None)
    tbl = db._tbl()
    items = tbl.query(
        KeyConditionExpression="pk = :pk AND begins_with(sk, :p)",
        ExpressionAttributeValues={":pk": db.pk("u1"), ":p": "REMINDER#"},
    )["Items"]
    # Not done — rolled forward
    assert items[0]["done"] is False
    new_when = items[0]["when_iso"]
    assert new_when != past


def test_proactive_writes_suggestion(ddb):
    today = dates.now_ist().date().isoformat()
    _seed_user_with_reminder("u1", f"{today}T10:00:00+05:30", "Fee follow-up")
    result = scheduled_app._proactive_morning({}, None)
    assert result["suggestions"] == 1
    msgs = db.list_messages("u1")
    assert any(m.get("source") == "proactive" for m in msgs)
    # Proactive must NOT execute a hand
    activity = db.list_activity("u1")
    assert len(activity) == 0


def test_proactive_skips_disabled(ddb):
    today = dates.now_ist().date().isoformat()
    db.put_profile("u1", {"sub": "u1", "email": "x@y.com", "proactive_enabled": False})
    db._tbl().put_item(Item={
        "pk": db.pk("u1"),
        "sk": f"REMINDER#{today}T10:00:00+05:30#r1",
        "reminder_id": "r1",
        "when_iso": f"{today}T10:00:00+05:30",
        "what": "X",
        "recurrence": "once",
        "done": False,
    })
    result = scheduled_app._proactive_morning({}, None)
    assert result["suggestions"] == 0
