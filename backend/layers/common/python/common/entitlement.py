"""Server-side entitlement check — trial / subscription / active.

The app cannot be trusted to know whether a user is entitled. Every agent turn
calls `check_entitlement` before spending tokens. Returns an Entitlement
dataclass so callers can branch on status without parsing dicts.

Statuses:
  - "trialing"   → allowed, but show trial_days_left
  - "active"     → allowed (subscription confirmed via Play)
  - "expired"    → blocked (trial ended, no subscription)
  - "cancelled"  → allowed until period_end, then expired
  - "past_due"   → allowed with warning for 3 days, then blocked
  - "none"       → no subscription record at all (shouldn't happen after auth trigger)
"""
from __future__ import annotations

import time
from dataclasses import dataclass

from . import config, db, errors


@dataclass
class Entitlement:
    allowed: bool
    status: str
    days_left: int | None = None
    period_end: int | None = None
    message_code: str | None = None


def _now() -> int:
    return int(time.time())


def check_entitlement(user_sub: str) -> Entitlement:
    """Return the current entitlement for the user. Never raises for expired —
    callers decide whether to block the request or just surface a banner.
    """
    sub = db.get_subscription(user_sub)
    if not sub:
        # No record — treat as trial that hasn't started (shouldn't happen,
        # but we're lenient rather than block a first-run user).
        return Entitlement(allowed=True, status="none")

    status = sub.get("status", "none")
    now = _now()

    if status == "trialing":
        ends = int(sub.get("trial_ends_at", 0))
        if ends == 0:
            # Malformed — start a fresh trial window from now
            trial_days = int(config.subscription_config().get("trial_days", 7))
            ends = now + trial_days * 86400
            db.put_subscription(user_sub, {**sub, "trial_ends_at": ends})
        if now < ends:
            days_left = max(1, int((ends - now + 86399) // 86400))
            return Entitlement(allowed=True, status="trialing", days_left=days_left, period_end=ends)
        # Trial ended — fall through to expired
        db.put_subscription(user_sub, {**sub, "status": "expired"})
        return Entitlement(allowed=False, status="expired", message_code="trial_expired")

    if status == "active":
        period_end = int(sub.get("period_end", 0))
        if period_end and now > period_end + 86400:  # 1-day grace
            db.put_subscription(user_sub, {**sub, "status": "expired"})
            return Entitlement(allowed=False, status="expired", message_code="subscription_expired")
        days_left = None
        if period_end:
            days_left = max(0, int((period_end - now) // 86400))
        return Entitlement(allowed=True, status="active", days_left=days_left, period_end=period_end or None)

    if status == "cancelled":
        period_end = int(sub.get("period_end", 0))
        if period_end and now < period_end:
            days_left = max(0, int((period_end - now) // 86400))
            return Entitlement(allowed=True, status="cancelled", days_left=days_left, period_end=period_end)
        return Entitlement(allowed=False, status="expired", message_code="subscription_expired")

    if status == "past_due":
        period_end = int(sub.get("period_end", 0))
        grace_until = period_end + 3 * 86400
        if now < grace_until:
            return Entitlement(allowed=True, status="past_due", days_left=None, period_end=period_end)
        return Entitlement(allowed=False, status="expired", message_code="subscription_past_due")

    # Unknown status → block
    return Entitlement(allowed=False, status="expired", message_code="trial_expired")


def require_entitlement(user_sub: str, locale: str = "en") -> Entitlement:
    """Raise TrialExpired when the user is not allowed to spend tokens."""
    ent = check_entitlement(user_sub)
    if not ent.allowed:
        raise errors.TrialExpired(ent.message_code or "trial_expired")
    return ent
