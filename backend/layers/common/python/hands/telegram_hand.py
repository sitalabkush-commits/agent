"""Telegram hand — send messages and voice notes via Bot API.

Requires: secrets/multi-hand-agent/telegram {bot_token, webhook_secret}
Incoming messages are routed by the webhook Lambda (see functions/tools).
"""
from __future__ import annotations

import requests

from common import db, errors, secrets

_API = "https://api.telegram.org/bot{token}/{method}"


def _token() -> str:
    return secrets.get_secret("telegram")["bot_token"]


def _call(method: str, payload: dict, *, timeout: int = 20) -> dict:
    url = _API.format(token=_token(), method=method)
    r = requests.post(url, json=payload, timeout=timeout)
    if r.status_code != 200:
        raise errors.HandFailure(f"telegram {method}: {r.status_code} {r.text[:200]}")
    data = r.json()
    if not data.get("ok"):
        raise errors.HandFailure(f"telegram {method}: {data.get('description')}")
    return data["result"]


def _resolve_chat_id(user_sub: str, chat_id: str | None) -> str:
    """'self' or None resolves to the chat id the user connected via /start."""
    if chat_id and chat_id != "self":
        return chat_id
    link = db.get_global_link("telegram", user_sub)  # reverse lookup by user
    if not link:
        # Fallback: find most recent link where value == user_sub
        # We store both directions to keep this O(1)
        raise errors.HandNotConnected("telegram chat not connected; send /start to the bot")
    return link


def send(args: dict, ctx) -> dict:
    chat_id = _resolve_chat_id(ctx.user_sub, args.get("chat_id"))
    text = args["text"]
    res = _call("sendMessage", {"chat_id": chat_id, "text": text, "parse_mode": "HTML"})
    return {"ok": True, "message_id": res.get("message_id"), "chat_id": chat_id}


def send_voice(user_sub: str, chat_id: str, s3_key: str) -> dict:
    """Upload an OGG/Opus voice file to Telegram. Used by voice replies."""
    import boto3
    from common import config

    s3 = boto3.client("s3", region_name=config.region())
    obj = s3.get_object(Bucket=config.bucket_name(), Key=s3_key)
    audio = obj["Body"].read()

    files = {"voice": ("voice.ogg", audio, "audio/ogg")}
    r = requests.post(
        _API.format(token=_token(), method="sendVoice"),
        data={"chat_id": chat_id},
        files=files,
        timeout=30,
    )
    if r.status_code != 200:
        raise errors.HandFailure(f"telegram sendVoice: {r.status_code}")
    return {"ok": True}


def preview(args: dict) -> dict:
    text = args.get("text", "")
    short = text[:120] + ("…" if len(text) > 120 else "")
    return {
        "en": f"Send this on Telegram:\n\"{short}\"",
    }


def register_chat(user_sub: str, chat_id: str) -> None:
    """Called by webhook when user sends /start <code>. Stores both directions."""
    db.put_global_link("telegram", chat_id, user_sub)
    db.put_global_link("telegram", user_sub, chat_id)
