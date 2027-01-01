"""Shared validators. Fail fast with ValidationError."""
from __future__ import annotations

import re

from . import errors

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^\+?[1-9]\d{6,14}$")     # E.164-ish
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LOCALE_RE = re.compile(r"^(en|bn|hi)$")


def require(obj: dict, key: str, *, kind: type | tuple[type, ...] | None = None):
    if key not in obj or obj[key] is None:
        raise errors.ValidationError(f"missing required field: {key}")
    val = obj[key]
    if kind is not None and not isinstance(val, kind):
        raise errors.ValidationError(f"field {key} has wrong type")
    return val


def as_email(s: str) -> str:
    s = (s or "").strip()
    if not EMAIL_RE.match(s):
        raise errors.ValidationError("invalid email")
    return s


def as_phone(s: str) -> str:
    s = re.sub(r"[\s\-()]", "", s or "")
    if not PHONE_RE.match(s):
        raise errors.ValidationError("invalid phone (E.164 expected)")
    return s


def as_date(s: str) -> str:
    if not DATE_RE.match(s or ""):
        raise errors.ValidationError("invalid date (YYYY-MM-DD expected)")
    return s


def as_locale(s: str) -> str:
    if not LOCALE_RE.match(s or ""):
        return "en"
    return s


def trim_str(s: str | None, max_len: int) -> str:
    if s is None:
        return ""
    return s[:max_len]


def clamp_int(v, lo: int, hi: int, default: int) -> int:
    try:
        n = int(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, n))
