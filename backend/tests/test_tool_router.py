import pytest
from common import errors, schemas
import tool_router
from tool_router import CallContext


def test_validate_args_ok():
    tool_router.validate_args("calculate", {"expression": "1+1"})


def test_validate_args_missing_required():
    with pytest.raises(Exception):
        tool_router.validate_args("calculate", {})


def test_validate_args_extra_property():
    with pytest.raises(Exception):
        tool_router.validate_args("calculate", {"expression": "1+1", "bogus": 1})


def test_execute_calculator():
    ctx = CallContext(user_sub="u1", confirmed=False)
    result = tool_router.execute("calculate", {"expression": "12% of 500"}, ctx)
    assert result["value"] == "60.00"


def test_execute_gst():
    ctx = CallContext(user_sub="u1", confirmed=False)
    result = tool_router.execute("gst_compute", {"amount": 1000, "rate_pct": 18}, ctx)
    assert result["total"] == "1180.00"


def test_execute_report_totals():
    ctx = CallContext(user_sub="u1", confirmed=False)
    result = tool_router.execute(
        "report_totals",
        {"rows": [{"amount": 100}, {"amount": 200}], "value_field": "amount"},
        ctx,
    )
    assert result["total"] == "300.00"


def test_confirmation_gate_raises_when_not_confirmed():
    ctx = CallContext(user_sub="u1", confirmed=False)
    with pytest.raises(errors.ConfirmationRequired):
        tool_router.execute(
            "gmail_send",
            {"to": "a@b.com", "subject": "hi", "body": "hello"},
            ctx,
        )


def test_unknown_tool():
    with pytest.raises(errors.ValidationError):
        tool_router.execute("does_not_exist", {}, CallContext(user_sub="u1"))
