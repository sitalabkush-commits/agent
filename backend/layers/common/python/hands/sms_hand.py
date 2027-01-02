"""SMS hand via AWS SNS."""
from __future__ import annotations

import re

import boto3

from common import config, errors, validation

_client = None


def _sns():
    global _client
    if _client is None:
        _client = boto3.client("sns", region_name=config.region())
    return _client


def send(args: dict, ctx) -> dict:
    to = validation.as_phone(args["to"])
    text = args["text"]
    if len(text) > 1600:
        raise errors.ValidationError("sms body too long (max 1600)")

    resp = _sns().publish(PhoneNumber=to, Message=text)
    return {"ok": True, "message_id": resp.get("MessageId"), "to": to}


def preview(args: dict) -> dict:
    to = args.get("to", "")
    text = args.get("text", "")
    short = text[:160] + ("…" if len(text) > 160 else "")
    return {
        "en": f"Send this SMS to {to}:\n\"{short}\"",
    }
