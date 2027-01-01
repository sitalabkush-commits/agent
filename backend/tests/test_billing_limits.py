import pytest
from common import errors
import usage as usage_mod


def test_check_limits_below_warn(ddb):
    r = usage_mod.check_limits("user-1")
    assert r["ok"] is True
    assert r["warning"] is False


def test_check_limits_warns_at_80(ddb):
    # Set monthly limit to 100, spend 85
    from common import db
    db.put_profile("user-1", {"monthly_limit_inr": 100})
    usage_mod.record_llm_call("user-1", 0, 0, 85.0)
    r = usage_mod.check_limits("user-1")
    assert r["warning"] is True
    assert r["pct"] == pytest.approx(85.0, rel=1e-2)


def test_check_limits_blocks_at_100(ddb):
    from common import db
    db.put_profile("user-1", {"monthly_limit_inr": 100})
    usage_mod.record_llm_call("user-1", 0, 0, 100.0)
    with pytest.raises(errors.SpendLimitReached):
        usage_mod.check_limits("user-1")


def test_summarise_returns_three_windows(ddb):
    usage_mod.record_llm_call("user-1", 100, 50, 1.5)
    s = usage_mod.summarise("user-1")
    assert s["today"]["calls"] == 1
    assert s["today"]["input_tokens"] == 100
    assert s["today"]["output_tokens"] == 50
    assert s["today"]["cost_inr"] == pytest.approx(1.5)
    assert s["week"]["calls"] == 1
    assert s["month"]["calls"] == 1
