"""WhatsApp Business Cloud API hand.

Requires: secrets/multi-hand-agent/whatsapp
  {phone_number_id, waba_id, access_token, verify_token, templates{}}
"""
from __future__ import annotations

import time

import requests

from common import db, errors, secrets, validation

_API = "https://graph.facebook.com/v19.0/{phone_id}/messages"


def _cfg() -> dict:
    return secrets.get_secret("whatsapp")


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {_cfg()['access_token']}",
        "Content-Type": "application/json",
    }


def _last_inbound_ts(user_sub: str, to: str) -> float:
    """Last inbound WhatsApp message time for this contact, 0 if none."""
    row = db.get_global_link("whatsapp_in", f"{user_sub}:{to}")
    try:
        return float(row) if row else 0.0
    except (TypeError, ValueError):
        return 0.0


def _needs_template(user_sub: str, to: str) -> bool:
    """Outside the 24h window we must use a template."""
    last = _last_inbound_ts(user_sub, to)
    return (time.time() - last) > 24 * 3600


def send(args: dict, ctx) -> dict:
    to = validation.as_phone(args["to"])
    cfg = _cfg()

    if args.get("template") or _needs_template(ctx.user_sub, to):
        template = args.get("template") or cfg["templates"].get("generic", "generic_v1")
        params = args.get("template_params") or [args.get("text", "Hello")]
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "template",
            "template": {
                "name": template,
                "language": {"code": "en"},
                "components": [
                    {"type": "body", "parameters": [{"type": "text", "text": p} for p in params]}
                ],
            },
        }
    else:
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": args.get("text", "")},
        }

    r = requests.post(
        _API.format(phone_id=cfg["phone_number_id"]),
        headers=_headers(),
        json=payload,
        timeout=20,
    )
    if r.status_code not in (200, 201):
        raise errors.HandFailure(f"whatsapp: {r.status_code} {r.text[:200]}")
    return {"ok": True, "to": to, "response": r.json()}


def preview(args: dict) -> dict:
    to = args.get("to", "")
    text = args.get("text", "")
    short = text[:160] + ("…" if len(text) > 160 else "")
    return {
        "en": f"Send this WhatsApp message to {to}:\n\"{short}\"",
    }


def record_inbound(user_sub: str, from_phone: str, text: str) -> None:
    """Called by the webhook Lambda when a user writes in."""
    db.put_global_link("whatsapp_in", f"{user_sub}:{from_phone}", str(time.time()))
    db.put_message(
        user_sub,
        f"wa-{int(time.time())}",
        {"role": "user", "content": text, "source": "whatsapp", "from": from_phone},
    )
