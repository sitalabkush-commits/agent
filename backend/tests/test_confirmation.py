import pytest
from common import db, errors
import confirmation
from tool_router import CallContext


def test_create_and_resolve_yes(ddb):
    pending = confirmation.create_pending(
        "user-1", "gmail_send",
        {"to": "a@b.com", "subject": "hi", "body": "hello"},
    )
    assert pending["call_id"]
    assert "preview" in pending
    rec = confirmation.resolve_pending("user-1", pending["call_id"], "yes")
    assert rec["decision"] == "yes"
    assert rec["tool"] == "gmail_send"
    # Second resolve returns None (single-use)
    assert confirmation.resolve_pending("user-1", pending["call_id"], "yes") is None


def test_resolve_no(ddb):
    pending = confirmation.create_pending(
        "user-1", "gmail_send",
        {"to": "a@b.com", "subject": "hi", "body": "hello"},
    )
    rec = confirmation.resolve_pending("user-1", pending["call_id"], "no")
    assert rec["decision"] == "no"


def test_resolve_invalid_decision(ddb):
    pending = confirmation.create_pending(
        "user-1", "gmail_send",
        {"to": "a@b.com", "subject": "hi", "body": "hello"},
    )
    with pytest.raises(errors.ValidationError):
        confirmation.resolve_pending("user-1", pending["call_id"], "maybe")
