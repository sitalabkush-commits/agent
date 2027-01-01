"""Structured JSON logging. Never logs message bodies or tokens."""
from __future__ import annotations

import json
import logging
import os
import time
from typing import Any

_LOGGER = logging.getLogger("mha")
_LOGGER.setLevel(logging.INFO)

# Keys whose values must be redacted before logging.
_REDACT_KEYS = {
    "token", "access_token", "refresh_token", "id_token",
    "api_key", "key_secret", "client_secret", "password",
    "authorization", "secret", "bot_token", "access_token",
    "body", "message_body", "content", "text",
}

_MAX_LEN = 400


def _redact(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {
            k: ("[REDACTED]" if k.lower() in _REDACT_KEYS else _redact(v))
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [_redact(v) for v in obj]
    if isinstance(obj, str) and len(obj) > _MAX_LEN:
        return obj[: _MAX_LEN - 15] + "...[truncated]"
    return obj


def log(event: str, **fields: Any) -> None:
    payload = {
        "ts": time.time(),
        "event": event,
        "stage": os.environ.get("STAGE", "prod"),
        **_redact(fields),
    }
    _LOGGER.info(json.dumps(payload, ensure_ascii=False, default=str))


def log_error(event: str, exc: Exception, **fields: Any) -> None:
    payload = {
        "ts": time.time(),
        "event": event,
        "error_type": type(exc).__name__,
        "error_msg": str(exc)[:_MAX_LEN],
        "stage": os.environ.get("STAGE", "prod"),
        **_redact(fields),
    }
    _LOGGER.error(json.dumps(payload, ensure_ascii=False, default=str))
