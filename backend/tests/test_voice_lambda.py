"""Tests for the voice Lambda — Whisper + Google Cloud TTS. No network calls."""
import base64
import json

import pytest

import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "voice_app", Path(__file__).resolve().parents[1] / "functions" / "voice" / "app.py")
voice_app = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(voice_app)


def _event(path, body, user_sub="u1"):
    return {
        "httpMethod": "POST",
        "path": path,
        "requestContext": {"authorizer": {"claims": {"sub": user_sub, "email": "u@x.com"}}},
        "body": json.dumps(body),
    }


@pytest.fixture
def providers(monkeypatch):
    calls = []

    def _post(url, data, headers):
        calls.append((url, data, headers))
        if url == voice_app.TTS_URL:
            return {"audioContent": base64.b64encode(b"mp3").decode()}
        return {"text": " hello ", "duration": 2.0}

    monkeypatch.setattr(voice_app, "_post", _post)
    monkeypatch.setattr(voice_app, "_api_key", lambda name: f"key-{name}")
    return calls


def test_unknown_route_404(ddb):
    assert voice_app.handler(_event("/voice/unknown", {}), None)["statusCode"] == 404


def test_speak_requires_text(ddb):
    assert voice_app.handler(_event("/voice/speak", {}), None)["statusCode"] == 400


def test_speak_returns_audio_and_records_cost(ddb, providers):
    resp = voice_app.handler(_event("/voice/speak", {"text": "Hello world"}), None)
    assert resp["statusCode"] == 200
    body = json.loads(resp["body"])
    assert base64.b64decode(body["audio_base64"]) == b"mp3"
    assert body["cost_inr"] > 0


def test_transcribe_returns_text(ddb, providers):
    audio = base64.b64encode(b"RIFF0000").decode()
    resp = voice_app.handler(_event("/voice/transcribe", {"audio_base64": audio}), None)
    assert resp["statusCode"] == 200
    assert json.loads(resp["body"])["text"] == "hello"
    assert b'name="model"\r\n\r\nwhisper-large-v3-turbo' in providers[0][1]


@pytest.mark.parametrize("body", [
    {},
    {"audio_base64": "!!!"},
    {"audio_base64": "aGk=", "content_type": "text/plain"},
])
def test_transcribe_rejects_bad_input(ddb, providers, body):
    assert voice_app.handler(_event("/voice/transcribe", body), None)["statusCode"] == 400
    assert not providers


def test_spend_limit_blocks_voice(ddb, providers):
    from common import db
    import usage as usage_mod
    db.put_profile("u1", {"monthly_limit_inr": 10})
    usage_mod.record_llm_call("u1", 0, 0, 10.0)
    assert voice_app.handler(_event("/voice/speak", {"text": "hi"}), None)["statusCode"] == 402
    assert not providers
