"""Per-user usage tracking + spend limits.

Every DeepSeek call and every paid cloud call writes to the user's usage row.
Before each call we check the monthly spend against the user's limit.
"""
from __future__ import annotations

import datetime as dt
from typing import Any

from common import config, db, errors

LIMIT_DEFAULT = 500.0  # INR, overridden per user in profile


def _today() -> str:
    return dt.datetime.utcnow().strftime("%Y-%m-%d")


def _month() -> str:
    return dt.datetime.utcnow().strftime("%Y-%m")


def _limit_for(user_sub: str) -> float:
    profile = db.get_profile(user_sub) or {}
    return float(profile.get("monthly_limit_inr") or
                 config.subscription_config().get("monthly_usage_limit_default_inr", LIMIT_DEFAULT))


def check_limits(user_sub: str) -> dict:
    """Raise SpendLimitReached if over 100%. Return a warning marker if over 80%."""
    limit = _limit_for(user_sub)
    if limit <= 0:
        return {"ok": True, "warning": False}

    month_key = db.usage_month_key(_month())
    row = db.get_usage(user_sub, month_key) or {}
    spent = float(row.get("cost_inr", 0.0))

    pct = (spent / limit) * 100.0 if limit else 0.0
    thresholds = config.subscription_config()
    warn_at = float(thresholds.get("warning_threshold_pct", 80))
    stop_at = float(thresholds.get("stop_threshold_pct", 100))

    if pct >= stop_at:
        raise errors.SpendLimitReached(f"{spent:.2f}/{limit:.2f} INR ({pct:.0f}%)")

    return {
        "ok": True,
        "warning": pct >= warn_at,
        "spent_inr": spent,
        "limit_inr": limit,
        "pct": round(pct, 2),
    }


def record_llm_call(user_sub: str, input_tokens: int, output_tokens: int, cost_inr: float) -> None:
    db.add_usage(
        user_sub,
        _today(),
        _month(),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        calls=1,
        cost_inr=cost_inr,
    )


def record_action(user_sub: str, tool: str, cost_inr: float = 0.0) -> None:
    db.add_usage(
        user_sub,
        _today(),
        _month(),
        actions=1,
        cost_inr=cost_inr,
        tool_breakdown={tool: cost_inr} if cost_inr else None,
    )


def record_voice(user_sub: str, *, kind: str, chars: int = 0, seconds: float = 0.0, cost_inr: float = 0.0) -> None:
    db.add_usage(
        user_sub,
        _today(),
        _month(),
        voice_chars=chars if kind == "tts" else 0,
        transcribe_seconds=seconds if kind == "stt" else 0.0,
        cost_inr=cost_inr,
        tool_breakdown={f"voice_{kind}": cost_inr} if cost_inr else None,
    )


def summarise(user_sub: str) -> dict[str, Any]:
    """Return today/week/month usage in one payload for the app."""
    today = _today()
    month = _month()

    today_row = db.get_usage(user_sub, db.usage_day_key(today)) or {}
    month_row = db.get_usage(user_sub, db.usage_month_key(month)) or {}

    # Week = last 7 days (query each day row)
    week_in = 0
    week_out = 0
    week_calls = 0
    week_cost = 0.0
    week_actions = 0
    for i in range(7):
        day = (dt.datetime.utcnow() - dt.timedelta(days=i)).strftime("%Y-%m-%d")
        row = db.get_usage(user_sub, db.usage_day_key(day)) or {}
        week_in += int(row.get("input_tokens", 0))
        week_out += int(row.get("output_tokens", 0))
        week_calls += int(row.get("calls", 0))
        week_cost += float(row.get("cost_inr", 0.0))
        week_actions += int(row.get("actions", 0))

    return {
        "today": {
            "input_tokens": int(today_row.get("input_tokens", 0)),
            "output_tokens": int(today_row.get("output_tokens", 0)),
            "calls": int(today_row.get("calls", 0)),
            "actions": int(today_row.get("actions", 0)),
            "cost_inr": round(float(today_row.get("cost_inr", 0.0)), 4),
        },
        "week": {
            "input_tokens": week_in,
            "output_tokens": week_out,
            "calls": week_calls,
            "actions": week_actions,
            "cost_inr": round(week_cost, 4),
        },
        "month": {
            "input_tokens": int(month_row.get("input_tokens", 0)),
            "output_tokens": int(month_row.get("output_tokens", 0)),
            "calls": int(month_row.get("calls", 0)),
            "actions": int(month_row.get("actions", 0)),
            "cost_inr": round(float(month_row.get("cost_inr", 0.0)), 4),
        },
        "limit_inr": _limit_for(user_sub),
    }
