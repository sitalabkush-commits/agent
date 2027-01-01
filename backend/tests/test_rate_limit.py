"""Per-user per-tool rate limiter."""
import pytest

from common import errors, rate_limit


def test_rate_limit_allows_under_threshold(ddb):
    for _ in range(5):
        rate_limit.check_and_bump("u1", "calculate", limit=10)


def test_rate_limit_blocks_over_threshold(ddb):
    for _ in range(10):
        rate_limit.check_and_bump("u1", "calculate", limit=10)
    with pytest.raises(errors.RateLimited):
        rate_limit.check_and_bump("u1", "calculate", limit=10)


def test_rate_limit_is_per_tool(ddb):
    for _ in range(10):
        rate_limit.check_and_bump("u1", "calculate", limit=10)
    # A different tool has its own bucket
    rate_limit.check_and_bump("u1", "gmail_send", limit=10)


def test_rate_limit_is_per_user(ddb):
    for _ in range(10):
        rate_limit.check_and_bump("u1", "calculate", limit=10)
    rate_limit.check_and_bump("u2", "calculate", limit=10)
