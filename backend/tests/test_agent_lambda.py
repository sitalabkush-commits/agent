"""Integration tests for the agent Lambda with mocked DeepSeek + mocked tools."""
from __future__ import annotations

import json

import pytest

from conftest import load_app

agent_app = load_app("agent")


def _event(user_sub="user-1", email="u@example.com", body=None):
    return {
        "requestContext": {
            "authorizer": {
                "claims": {"sub": user_sub, "email": email}
            }
        },
        "body": json.dumps(body or {}),
    }


def _resp_body(resp):
    return json.loads(resp["body"])


def test_simple_chat_no_tool(ddb, fake_deepseek):
    fake_deepseek["scripted"].append({
        "choices": [{"message": {"role": "assistant", "content": "Hello!"}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5},
    })
    resp = agent_app.handler(_event(body={"message": "hi", "locale": "en"}), None)
    assert resp["statusCode"] == 200
    body = _resp_body(resp)
    assert body["type"] == "message"
    assert body["content"] == "Hello!"


def test_tool_call_calculate(ddb, fake_deepseek):
    # First call: model asks for calculator
    fake_deepseek["scripted"].append({
        "choices": [{
            "message": {
                "role": "assistant",
                "content": "",
                "tool_calls": [{
                    "id": "call_1",
                    "type": "function",
                    "function": {"name": "calculate", "arguments": json.dumps({"expression": "12% of 500"})},
                }],
            },
        }],
        "usage": {"prompt_tokens": 20, "completion_tokens": 10},
    })
    # Second call: model writes final answer
    fake_deepseek["scripted"].append({
        "choices": [{"message": {"role": "assistant", "content": "That's ₹60.00."}}],
        "usage": {"prompt_tokens": 30, "completion_tokens": 8},
    })

    resp = agent_app.handler(_event(body={"message": "What is 12% of 500?", "locale": "en"}), None)
    body = _resp_body(resp)
    assert body["type"] == "message"
    assert "60.00" in body["content"]


def test_confirmation_flow_yes(ddb, fake_deepseek):
    # Turn 1: user asks to send email, model calls gmail_send
    fake_deepseek["scripted"].append({
        "choices": [{
            "message": {
                "role": "assistant",
                "content": "",
                "tool_calls": [{
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "gmail_send",
                        "arguments": json.dumps({"to": "a@b.com", "subject": "hi", "body": "hello"}),
                    },
                }],
            },
        }],
        "usage": {"prompt_tokens": 20, "completion_tokens": 10},
    })

    resp1 = agent_app.handler(_event(body={"message": "send hi to a@b.com", "locale": "en"}), None)
    body1 = _resp_body(resp1)
    assert body1["type"] == "confirmation"
    call_id = body1["call_id"]
    assert call_id

    # Turn 2: user says yes
    fake_deepseek["scripted"].append({
        "choices": [{"message": {"role": "assistant", "content": "Sent."}}],
        "usage": {"prompt_tokens": 20, "completion_tokens": 5},
    })

    # Patch the gmail_send hand so it doesn't touch network
    import importlib
    gmail_hand = importlib.import_module("hands.gmail_hand")
    if hasattr(gmail_hand, "send"):
        gmail_hand.send = lambda args, ctx: {"ok": True, "to": args["to"]}

    resp2 = agent_app.handler(_event(body={"confirmed_call_id": call_id, "decision": "yes", "locale": "en"}), None)
    body2 = _resp_body(resp2)
    assert body2["type"] == "message"


def test_confirmation_flow_no(ddb, fake_deepseek):
    fake_deepseek["scripted"].append({
        "choices": [{
            "message": {
                "role": "assistant",
                "content": "",
                "tool_calls": [{
                    "id": "call_1",
                    "type": "function",
                    "function": {
                        "name": "gmail_send",
                        "arguments": json.dumps({"to": "a@b.com", "subject": "hi", "body": "hello"}),
                    },
                }],
            },
        }],
        "usage": {"prompt_tokens": 20, "completion_tokens": 10},
    })
    resp1 = agent_app.handler(_event(body={"message": "send hi", "locale": "en"}), None)
    call_id = _resp_body(resp1)["call_id"]

    resp2 = agent_app.handler(_event(body={"confirmed_call_id": call_id, "decision": "no", "locale": "en"}), None)
    body2 = _resp_body(resp2)
    assert body2["type"] == "message"
    assert "didn't" in body2["content"].lower() or "did not" in body2["content"].lower()


def test_requires_identity(ddb):
    resp = agent_app.handler({"body": "{}"}, None)
    assert resp["statusCode"] >= 400
