"""Tests for the usage Lambda."""
import json

import pytest

from conftest import load_app

usage_app = load_app("usage")
from common import db
import usage as usage_mod


def _event(user_sub="u1", email="u@example.com"):
    return {
        "requestContext": {"authorizer": {"claims": {"sub": user_sub, "email": email}}},
        "queryStringParameters": {"locale": "en"},
    }


def test_usage_empty(ddb):
    resp = usage_app.handler(_event(), None)
    assert resp["statusCode"] == 200
    body = json.loads(resp["body"])
    assert body["today"]["calls"] == 0
    assert body["month"]["cost_inr"] == 0.0


def test_usage_after_calls(ddb):
    usage_mod.record_llm_call("u1", 100, 50, 1.5)
    usage_mod.record_action("u1", "calculate")
    resp = usage_app.handler(_event(), None)
    body = json.loads(resp["body"])
    assert body["today"]["input_tokens"] == 100
    assert body["today"]["output_tokens"] == 50
    assert body["today"]["actions"] == 1
    assert body["today"]["cost_inr"] == pytest.approx(1.5)
