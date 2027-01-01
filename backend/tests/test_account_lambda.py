"""Account Lambda — delete account and subscription flows."""
import json
import time

import boto3

from common import db
from conftest import load_app

account_app = load_app("account")


def _event(method="DELETE", path="/account/delete", user_sub="u-del", body=None):
    return {
        "httpMethod": method,
        "path": path,
        "requestContext": {"authorizer": {"claims": {"sub": user_sub, "email": "u@x.com"}}},
        "body": json.dumps(body) if body else None,
    }


def test_delete_account_removes_data(ddb, monkeypatch):
    # Fake S3 bucket; skip the real Cognito call
    boto3.client("s3", region_name="ap-south-1").create_bucket(
        Bucket="test-bucket",
        CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
    )
    monkeypatch.setattr(account_app, "_delete_cognito_user", lambda sub: None)

    # Seed
    db.put_profile("u-del", {"sub": "u-del"})
    db.put_message("u-del", "m1", {"role": "user", "content": "hi"})
    db.put_activity("u-del", "a1", {"tool": "x", "status": "ok"})
    db.put_memory("u-del", "mem1", "remember this")

    resp = account_app.handler(_event(), None)
    assert resp["statusCode"] == 200
    # Confirm data gone
    assert db.get_profile("u-del") is None
    assert db.list_messages("u-del") == []
    assert db.list_activity("u-del") == []
    assert db.list_memory("u-del") == []


def test_start_trial_once(ddb):
    resp1 = account_app.handler(
        _event(method="POST", path="/account/subscription", body={"action": "start_trial"}), None
    )
    b1 = json.loads(resp1["body"])
    assert b1["status"] == "trialing"
    assert "trial_ends_at" in b1

    resp2 = account_app.handler(
        _event(method="POST", path="/account/subscription", body={"action": "start_trial"}), None
    )
    b2 = json.loads(resp2["body"])
    assert b2.get("already_started") is True
