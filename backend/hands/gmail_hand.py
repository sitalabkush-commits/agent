"""Gmail hand — search, summarise, draft, send.

Uses the user's Google OAuth tokens stored (encrypted) under
USER#<sub> / OAUTH#google. Access tokens are auto-refreshed.
"""
from __future__ import annotations

import base64
import email
from email.mime.text import MIMEText
from typing import Any

import requests

from common import crypto, db, errors, secrets

_TOKEN_URL = "https://oauth2.googleapis.com/token"
_GMAIL_BASE = "https://gmail.googleapis.com/gmail/v1/users/me"


def _tokens(user_sub: str) -> dict:
    rec = db.get_oauth(user_sub, "google")
    if not rec:
        raise errors.HandNotConnected("google not connected")
    return crypto.decrypt_json(rec["payload"])


def _access_token(user_sub: str) -> str:
    tok = _tokens(user_sub)
    access = tok.get("access_token")
    refresh = tok.get("refresh_token")
    if not access:
        return _refresh(user_sub, refresh)
    # Try the token; if 401, refresh once
    r = requests.get(
        f"{_GMAIL_BASE}/profile",
        headers={"Authorization": f"Bearer {access}"},
        timeout=15,
    )
    if r.status_code == 401 and refresh:
        access = _refresh(user_sub, refresh)
    return access


def _refresh(user_sub: str, refresh: str) -> str:
    if not refresh:
        raise errors.HandNotConnected("google refresh token missing; reconnect")
    cfg = secrets.get_secret("google")
    r = requests.post(
        _TOKEN_URL,
        data={
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "refresh_token": refresh,
            "grant_type": "refresh_token",
        },
        timeout=15,
    )
    if r.status_code != 200:
        raise errors.HandNotConnected("google refresh failed; reconnect")
    data = r.json()
    new_access = data["access_token"]
    # Merge and save
    tok = _tokens(user_sub)
    tok["access_token"] = new_access
    if "refresh_token" in data:
        tok["refresh_token"] = data["refresh_token"]
    db.put_oauth(user_sub, "google", crypto.encrypt_json(tok), tok.get("scopes", []))
    return new_access


def _headers(user_sub: str) -> dict:
    return {"Authorization": f"Bearer {_access_token(user_sub)}"}


def search(args: dict, ctx) -> dict:
    query = args["query"]
    max_results = int(args.get("max_results", 5))
    r = requests.get(
        f"{_GMAIL_BASE}/messages",
        headers=_headers(ctx.user_sub),
        params={"q": query, "maxResults": min(max_results, 20)},
        timeout=20,
    )
    if r.status_code != 200:
        raise errors.HandFailure(f"gmail search: {r.status_code}")
    ids = [m["id"] for m in r.json().get("messages", [])]
    snippets = []
    for mid in ids:
        d = requests.get(
            f"{_GMAIL_BASE}/messages/{mid}",
            headers=_headers(ctx.user_sub),
            params={"format": "metadata", "metadataHeaders": ["From", "Subject", "Date"]},
            timeout=15,
        )
        if d.status_code == 200:
            data = d.json()
            hdrs = {h["name"]: h["value"] for h in data.get("payload", {}).get("headers", [])}
            snippets.append({
                "id": mid,
                "from": hdrs.get("From", ""),
                "subject": hdrs.get("Subject", ""),
                "date": hdrs.get("Date", ""),
                "snippet": data.get("snippet", "")[:200],
            })
    return {"count": len(snippets), "messages": snippets}


def summarise(args: dict, ctx) -> dict:
    res = search(args, ctx)
    msgs = res["messages"]
    if not msgs:
        return {"summary": "No matching emails.", "count": 0}
    lines = [f"- {m['from']} | {m['subject']} — {m['snippet']}" for m in msgs]
    return {
        "count": len(msgs),
        "summary": "Recent emails:\n" + "\n".join(lines),
        "messages": msgs,
    }


def _build_raw(to: str, subject: str, body: str) -> str:
    msg = MIMEText(body, "plain", "utf-8")
    msg["To"] = to
    msg["Subject"] = subject
    return base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")


def draft(args: dict, ctx) -> dict:
    raw = _build_raw(args["to"], args["subject"], args["body"])
    r = requests.post(
        f"{_GMAIL_BASE}/drafts",
        headers=_headers(ctx.user_sub),
        json={"message": {"raw": raw}},
        timeout=20,
    )
    if r.status_code not in (200, 201):
        raise errors.HandFailure(f"gmail draft: {r.status_code} {r.text[:200]}")
    return {"ok": True, "draft_id": r.json().get("id")}


def send(args: dict, ctx) -> dict:
    raw = _build_raw(args["to"], args["subject"], args["body"])
    r = requests.post(
        f"{_GMAIL_BASE}/messages/send",
        headers=_headers(ctx.user_sub),
        json={"raw": raw},
        timeout=20,
    )
    if r.status_code not in (200, 201):
        raise errors.HandFailure(f"gmail send: {r.status_code} {r.text[:200]}")
    return {"ok": True, "message_id": r.json().get("id"), "to": args["to"]}


def preview(args: dict) -> dict:
    to = args.get("to", "")
    subject = args.get("subject", "")
    body = args.get("body", "")
    short = body[:200] + ("…" if len(body) > 200 else "")
    return {
        "en": f"Send this email to {to}:\nSubject: {subject}\n\n{short}",
    }
