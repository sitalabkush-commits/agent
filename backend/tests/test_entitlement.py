"""Tests for the entitlement gate."""
import time

import pytest

from common import db, entitlement, errors


def _seed(user_sub: str, **fields):
    db.put_subscription(user_sub, {**fields})


def test_trial_active(ddb):
    _seed("u1", status="trialing", trial_ends_at=int(time.time()) + 3 * 86400)
    e = entitlement.check_entitlement("u1")
    assert e.allowed is True
    assert e.status == "trialing"
    assert e.days_left == 3


def test_trial_expired(ddb):
    _seed("u1", status="trialing", trial_ends_at=int(time.time()) - 86400)
    e = entitlement.check_entitlement("u1")
    assert e.allowed is False
    assert e.status == "expired"
    # Side effect: DB status flipped
    assert db.get_subscription("u1")["status"] == "expired"


def test_active_subscription(ddb):
    _seed("u1", status="active", period_end=int(time.time()) + 20 * 86400)
    e = entitlement.check_entitlement("u1")
    assert e.allowed is True
    assert e.status == "active"
    assert e.days_left == 19 or e.days_left == 20


def test_active_past_period_grace(ddb):
    # 12 hours past period_end — still inside the 1-day grace
    _seed("u1", status="active", period_end=int(time.time()) - 12 * 3600)
    e = entitlement.check_entitlement("u1")
    assert e.allowed is True


def test_active_beyond_grace_expired(ddb):
    _seed("u1", status="active", period_end=int(time.time()) - 2 * 86400)
    e = entitlement.check_entitlement("u1")
    assert e.allowed is False


def test_cancelled_still_allowed_until_period_end(ddb):
    _seed("u1", status="cancelled", period_end=int(time.time()) + 5 * 86400)
    e = entitlement.check_entitlement("u1")
    assert e.allowed is True
    assert e.status == "cancelled"


def test_past_due_grace_then_blocked(ddb):
    _seed("u1", status="past_due", period_end=int(time.time()) - 86400)
    e = entitlement.check_entitlement("u1")
    assert e.allowed is True  # inside 3-day grace
    _seed("u1", status="past_due", period_end=int(time.time()) - 5 * 86400)
    e2 = entitlement.check_entitlement("u1")
    assert e2.allowed is False


def test_require_raises_trial_expired(ddb):
    _seed("u1", status="expired")
    with pytest.raises(errors.TrialExpired):
        entitlement.require_entitlement("u1")


def test_no_record_allowed_gracefully(ddb):
    e = entitlement.check_entitlement("never-seen-user")
    assert e.allowed is True
    assert e.status == "none"
