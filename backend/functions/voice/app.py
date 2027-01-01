"""Voice Lambda — Whisper (STT) + Google Cloud Text-to-Speech (TTS).

Endpoints:
  POST /voice/transcribe   body: {audio_base64, content_type, locale}
                           -> {text, cost_inr, locale}
  POST /voice/speak        body: {text, locale}
                           -> {audio_base64, content_type, cost_inr}

The phone's built-in speech engine is the default. This Lambda is used when the
user switches to "cloud" in Settings, or when the phone engine is unavailable.

Secrets: multi-hand-agent/stt and multi-hand-agent/google-tts, each
{"api_key": "..."}. Only the standard library is used for HTTP.
"""
from __future__ import annotations

import base64
import binascii
import json
import os
import urllib.request
import uuid

import usage
from common import auth, config, errors, logging_utils, secrets, validation

STT_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
STT_MODEL = "whisper-large-v3-turbo"
TTS_URL = "https://texttospeech.googleapis.com/v1/text:synthesize"
TTS_VOICE = "en-IN-Neural2-A"

MAX_AUDIO_BYTES = 4 * 1024 * 1024   # stays under the Lambda request limit
MAX_TTS_BYTES = 5000                # Google limit per request

_EXT = {"audio/wav": "wav", "audio/mp4": "m4a", "audio/ogg": "ogg",
        "audio/webm": "webm", "audio/mpeg": "mp3"}


def _resp(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def _body(event) -> dict:
    raw = event.get("body") or "{}"
    try:
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode("utf-8")
        data = json.loads(raw)
    except (ValueError, binascii.Error):
        raise errors.ValidationError("body must be JSON")
    if not isinstance(data, dict):
        raise errors.ValidationError("body must be a JSON object")
    return data


def _inr(usd: float) -> float:
    return round(usd * config.pricing_config()["deepseek"]["usd_to_inr_fixed"], 6)


def _cost_tts(chars: int) -> float:
    return _inr(chars / 1_000_000 * config.pricing_config()["google_tts"]["usd_per_million_chars"])


def _cost_stt(seconds: float) -> float:
    p = config.pricing_config()["whisper"]
    return _inr(max(seconds, p["min_billed_seconds"]) / 3600 * p["usd_per_hour"])


def _api_key(name: str) -> str:
    key = secrets.get_secret(name).get("api_key", "")
    if not key or key == "REPLACE":
        raise errors.HandFailure(f"secret {name} is not set")
    return key


def _post(url: str, data: bytes, headers: dict) -> dict:
    # Provider error bodies are not passed to the client.
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read())
    except (OSError, ValueError) as exc:
        logging_utils.log_error("voice.provider_failed", exc)
        raise errors.HandFailure("voice provider request failed")


def _multipart(fields: dict, filename: str, content_type: str, audio: bytes) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    out = b""
    for name, value in fields.items():
        out += (f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"'
                f"\r\n\r\n{value}\r\n").encode()
    out += (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
            f'filename="{filename}"\r\nContent-Type: {content_type}\r\n\r\n').encode()
    out += audio + f"\r\n--{boundary}--\r\n".encode()
    return out, f"multipart/form-data; boundary={boundary}"


def _transcribe(audio: bytes, content_type: str, locale: str) -> tuple[str, float]:
    """Return (text, duration in seconds)."""
    data, ctype = _multipart(
        {"model": os.environ.get("STT_MODEL", STT_MODEL), "language": locale,
         "response_format": "verbose_json"},
        f"voice.{_EXT[content_type]}", content_type, audio,
    )
    out = _post(os.environ.get("STT_URL", STT_URL), data, {
        "Authorization": f"Bearer {_api_key('stt')}",
        "Content-Type": ctype,
        # Some providers' firewalls reject the default urllib agent.
        "User-Agent": "multi-hand-agent/1.0",
    })
    # 16 kHz mono 16-bit WAV is 32000 bytes per second.
    seconds = float(out.get("duration") or len(audio) / 32000)
    return (out.get("text") or "").strip(), seconds


def _speak(text: str) -> bytes:
    voice = os.environ.get("TTS_VOICE", TTS_VOICE)
    payload = {
        "input": {"text": text},
        "voice": {"languageCode": "-".join(voice.split("-")[:2]), "name": voice},
        "audioConfig": {"audioEncoding": "MP3"},
    }
    out = _post(TTS_URL, json.dumps(payload).encode(), {
        "X-Goog-Api-Key": _api_key("google-tts"),
        "Content-Type": "application/json; charset=utf-8",
    })
    if not out.get("audioContent"):
        raise errors.HandFailure("empty audio from TTS")
    return base64.b64decode(out["audioContent"])


def handler(event, context):  # noqa: ANN001
    locale = "en"
    try:
        ident = auth.identity_from_event(event)
        body = _body(event)
        locale = validation.as_locale(body.get("locale", "en"))
        method = (event.get("httpMethod") or "").upper()
        route = event.get("path", "").rstrip("/").rsplit("/", 1)[-1]

        if method != "POST" or route not in ("transcribe", "speak"):
            raise errors.NotFound("unknown voice route")

        usage.check_limits(ident.sub)

        if route == "transcribe":
            audio_b64 = validation.require(body, "audio_base64", kind=str)
            content_type = body.get("content_type", "audio/wav")
            if content_type not in _EXT:
                raise errors.ValidationError("unsupported audio type")
            try:
                audio = base64.b64decode(audio_b64, validate=True)
            except (ValueError, binascii.Error):
                raise errors.ValidationError("audio_base64 is not valid")
            if not audio or len(audio) > MAX_AUDIO_BYTES:
                raise errors.ValidationError("audio is empty or too large")
            text, seconds = _transcribe(audio, content_type, locale)
            cost = _cost_stt(seconds)
            usage.record_voice(ident.sub, kind="stt", seconds=seconds, cost_inr=cost)
            return _resp(200, {"text": text, "cost_inr": cost, "locale": locale})

        text = validation.require(body, "text", kind=str).strip()
        text = text.encode()[:MAX_TTS_BYTES].decode("utf-8", errors="ignore")
        if not text:
            raise errors.ValidationError("text is empty")
        audio = _speak(text)
        cost = _cost_tts(len(text))
        usage.record_voice(ident.sub, kind="tts", chars=len(text), cost_inr=cost)
        return _resp(200, {
            "audio_base64": base64.b64encode(audio).decode("ascii"),
            "content_type": "audio/mpeg",
            "cost_inr": cost,
        })

    except errors.AppError as e:
        status, payload = errors.to_error(e, locale)
        return _resp(status, payload)
    except Exception as exc:  # noqa: BLE001
        logging_utils.log_error("voice.handler_failed", exc)
        _, payload = errors.to_error(errors.AppError(), locale)
        return _resp(500, payload)
