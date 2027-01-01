"""Tests for webhook signature verification and routing."""
import base64
import hashlib
import hmac
import json

import pytest

from conftest import load_app

tools_app = load_app("tools")
from common import db, secrets


def _telegram_event(update: dict, secret: str = "test-secret"):
    return {
        "httpMethod": "POST",
        "path": "/tools/webhook/telegram",
        "pathParameters": {"proxy": "webhook/telegram"},
        "headers": {"X-Telegram-Bot-Api-Secret-Token": secret},
        "body": json.dumps(update),
    }


def _whatsapp_event(payload: dict, secret_token: str = "wa-token"):
    raw = json.dumps(payload)
    sig = "sha256=" + hmac.new(secret_token.encode(), raw.encode(), hashlib.sha256).hexdigest()
    return {
        "httpMethod": "POST",
        "path": "/tools/webhook/whatsapp",
        "pathParameters": {"proxy": "webhook/whatsapp"},
        "headers": {"X-Hub-Signature-256": sig},
        "body": raw,
    }


def _razorpay_event(payload: dict, webhook_secret: str = "rzp-secret"):
    raw = json.dumps(payload)
    sig = hmac.new(webhook_secret.encode(), raw.encode(), hashlib.sha256).hexdigest()
    return {
        "httpMethod": "POST",
        "path": "/tools/webhook/razorpay",
        "pathParameters": {"proxy": "webhook/razorpay"},
        "headers": {"X-Razorpay-Signature": sig},
        "body": raw,
    }


@pytest.fixture
def seeded_secrets(ddb, monkeypatch):
    """Patch secrets.get_secret to return test values."""
    values = {
        "telegram": {"bot_token": "123:abc", "webhook_secret": "test-secret"},
        "whatsapp": {"phone_number_id": "1", "waba_id": "2", "access_token": "wa-token",
                     "verify_token": "verify", "templates": {"generic": "generic_v1"}},
        "razorpay": {"key_id": "rzp", "key_secret": "s", "webhook_secret": "rzp-secret"},
    }
    monkeypatch.setattr(secrets, "get_secret", lambda name: values[name])


def test_telegram_bad_secret_rejected(ddb, seeded_secrets):
    ev = _telegram_event({"message": {"text": "hi", "chat": {"id": 1}}}, secret="wrong")
    resp = tools_app.handler(ev, None)
    assert resp["statusCode"] == 401


def test_telegram_start_registers_chat(ddb, seeded_secrets):
    # Seed a user so /start <sub> succeeds
    db.put_profile("user-abc", {"sub": "user-abc", "email": "a@b.com"})
    ev = _telegram_event({"message": {"text": "/start user-abc", "chat": {"id": 42}}})
    resp = tools_app.handler(ev, None)
    assert resp["statusCode"] == 200
    assert db.get_global_link("telegram", "42") == "user-abc"


def test_telegram_message_stored(ddb, seeded_secrets):
    db.put_global_link("telegram", "42", "user-abc")
    ev = _telegram_event({"update_id": 1, "message": {"text": "hello", "chat": {"id": 42}}})
    resp = tools_app.handler(ev, None)
    assert resp["statusCode"] == 200
    msgs = db.list_messages("user-abc")
    assert any(m.get("source") == "telegram" for m in msgs)


def test_whatsapp_verify_handshake(ddb, seeded_secrets):
    ev = {
        "httpMethod": "GET",
        "path": "/tools/webhook/whatsapp",
        "pathParameters": {"proxy": "webhook/whatsapp"},
        "queryStringParameters": {"hub.verify_token": "verify", "hub.challenge": "12345"},
    }
    resp = tools_app.handler(ev, None)
    assert resp["statusCode"] == 200
    assert resp["body"] == "12345"


def test_whatsapp_bad_signature_rejected(ddb, seeded_secrets):
    ev = _whatsapp_event({"entry": []}, secret_token="wrong")
    resp = tools_app.handler(ev, None)
    assert resp["statusCode"] == 401


def test_whatsapp_inbound_recorded(ddb, seeded_secrets):
    db.put_global_link("whatsapp", "919999999999", "user-abc")
    payload = {
        "entry": [{
            "changes": [{
                "value": {
                    "messages": [{
                        "from": "919999999999",
                        "text": {"body": "hello wa"},
                    }]
                }
            }]
        }]
    }
    ev = _whatsapp_event(payload)
    resp = tools_app.handler(ev, None)
    assert resp["statusCode"] == 200
    msgs = db.list_messages("user-abc")
    assert any(m.get("source") == "whatsapp" for m in msgs)


def test_razorpay_bad_signature_rejected(ddb, seeded_secrets):
    ev = _razorpay_event({"event": "payment_link.paid"}, webhook_secret="wrong")
    resp = tools_app.handler(ev, None)
    assert resp["statusCode"] == 401


def test_razorpay_paid_writes_message(ddb, seeded_secrets):
    db.put_global_link("razorpay", "ref-123", "user-abc")
    payload = {
        "event": "payment_link.paid",
        "payload": {"payment_link": {"entity": {"reference_id": "ref-123"}}},
    }
    ev = _razorpay_event(payload)
    resp = tools_app.handler(ev, None)
    assert resp["statusCode"] == 200
    msgs = db.list_messages("user-abc")
    assert any(m.get("source") == "razorpay" for m in msgs)
