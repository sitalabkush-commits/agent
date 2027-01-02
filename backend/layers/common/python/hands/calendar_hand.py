"""Google Calendar hand — read, create, free slots."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import requests

from common import errors
from hands import gmail_hand

_BASE = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
_FREEBUSY = "https://www.googleapis.com/calendar/v3/freeBusy"


def _headers(user_sub: str) -> dict:
    return {"Authorization": f"Bearer {gmail_hand._access_token(user_sub)}"}


def read(args: dict, ctx) -> dict:
    r = requests.get(
        _BASE,
        headers=_headers(ctx.user_sub),
        params={
            "timeMin": args["start_iso"],
            "timeMax": args["end_iso"],
            "maxResults": min(int(args.get("max_results", 20)), 50),
            "singleEvents": "true",
            "orderBy": "startTime",
        },
        timeout=20,
    )
    if r.status_code != 200:
        raise errors.HandFailure(f"calendar read: {r.status_code}")
    events = []
    for e in r.json().get("items", []):
        events.append({
            "id": e.get("id"),
            "title": e.get("summary", "(untitled)"),
            "start": e.get("start", {}).get("dateTime") or e.get("start", {}).get("date"),
            "end": e.get("end", {}).get("dateTime") or e.get("end", {}).get("date"),
        })
    return {"events": events, "count": len(events)}


def create(args: dict, ctx) -> dict:
    body = {
        "summary": args["title"],
        "start": {"dateTime": args["start_iso"]},
        "end": {"dateTime": args["end_iso"]},
    }
    if args.get("description"):
        body["description"] = args["description"]
    r = requests.post(
        _BASE,
        headers={**_headers(ctx.user_sub), "Content-Type": "application/json"},
        json=body,
        timeout=20,
    )
    if r.status_code not in (200, 201):
        raise errors.HandFailure(f"calendar create: {r.status_code} {r.text[:200]}")
    data = r.json()
    return {"ok": True, "event_id": data.get("id"), "html_link": data.get("htmlLink")}


def free_slots(args: dict, ctx) -> dict:
    start = args["start_iso"]
    end = args["end_iso"]
    duration = int(args.get("duration_min", 60))

    # Ask the freeBusy endpoint for busy intervals
    r = requests.post(
        _FREEBUSY,
        headers={**_headers(ctx.user_sub), "Content-Type": "application/json"},
        json={
            "timeMin": start,
            "timeMax": end,
            "items": [{"id": "primary"}],
        },
        timeout=20,
    )
    if r.status_code != 200:
        raise errors.HandFailure(f"calendar freebusy: {r.status_code}")

    busy = r.json().get("calendars", {}).get("primary", {}).get("busy", [])
    busy_intervals = [
        (datetime.fromisoformat(b["start"].replace("Z", "+00:00")),
         datetime.fromisoformat(b["end"].replace("Z", "+00:00")))
        for b in busy
    ]
    busy_intervals.sort()

    cur = datetime.fromisoformat(start.replace("Z", "+00:00"))
    end_dt = datetime.fromisoformat(end.replace("Z", "+00:00"))
    step = timedelta(minutes=duration)

    slots = []
    while cur + step <= end_dt:
        slot_end = cur + step
        overlaps = any(cur < b_end and slot_end > b_start for b_start, b_end in busy_intervals)
        if not overlaps:
            slots.append({"start": cur.isoformat(), "end": slot_end.isoformat()})
        cur += timedelta(minutes=30)
        if len(slots) >= 20:
            break

    return {"slots": slots, "count": len(slots), "duration_min": duration}


def preview(args: dict) -> dict:
    return {
        "en": f"Create calendar event '{args.get('title', '')}' at {args.get('start_iso', '')}",
    }
