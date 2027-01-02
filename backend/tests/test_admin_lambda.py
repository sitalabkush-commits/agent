"""Admin Lambda requires admin email."""
import json

from conftest import load_app

admin_app = load_app("admin")
import usage as usage_mod


def _event(email="admin@example.com"):
    return {
        "requestContext": {"authorizer": {"claims": {"sub": "u-admin", "email": email}}},
    }


def test_admin_allowed(ddb):
    resp = admin_app.handler(_event(), None)
    assert resp["statusCode"] == 200
    body = json.loads(resp["body"])
    assert "total_cost_month_inr" in body


def test_non_admin_forbidden(ddb):
    resp = admin_app.handler(_event("someone@else.com"), None)
    assert resp["statusCode"] == 403


def test_admin_sees_per_user_and_per_tool(ddb):
    usage_mod.record_llm_call("u1", 10, 5, 2.5)
    resp = admin_app.handler(_event(), None)
    body = json.loads(resp["body"])
    assert body["total_cost_month_inr"] >= 2.5
    assert any(u["user"] == "u1" for u in body["top_users"])
