"""Tools Lambda — exposes two route families under /tools/*:

  POST /tools/webhook/telegram          (unauthenticated, verify by secret_token)
  GET  /tools/webhook/whatsapp          (verify_token handshake)
  POST /tools/webhook/whatsapp          (verify X-Hub-Signature-256)
  POST /tools/webhook/razorpay          (verify X-Razorpay-Signature)

  GET  /tools/settings                  (list hands + connected state)
  POST /tools/settings                  (toggle one hand on/off)
  POST /tools/connect/{provider}        (store OAuth tokens or chat id)
  DELETE /tools/connect/{provider}      (disconnect)
  POST /tools/files/upload-url          (presigned S3 PUT for user files)
  POST /tools/files/ingest              (RAG ingest from S3 key)
  GET  /tools/files                     (list RAG docs)
  DELETE /tools/files/{doc_id}          (delete a RAG doc)
  GET  /tools/memory                    (list memory)
  DELETE /tools/memory/{memory_id}      (delete memory)
  GET  /tools/activity                  (activity log)
  POST /tools/memory                    (add a memory manually)

Auth is Cognito for the /settings, /connect, /files, /memory, /activity routes.
The webhook routes are handled WITHOUT the Cognito authorizer — the SAM template
attaches those paths to this same Lambda but the API Gateway route auth is
overridden via `Auth: Authorizer: NONE` (see template update below).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
import urllib.parse
import uuid

import boto3
import requests

from common import auth, config, crypto, db, errors, logging_utils, schemas, validation

# Import hands lazily to keep cold start light for webhook-only traffic.


def _ok(body, status: int = 200) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def _err(status: int, payload: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps(payload, ensure_ascii=False),
    }


def _body(event) -> dict:
    raw = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8", errors="ignore")
    try:
        return json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        return {}


def _path_parts(event) -> list[str]:
    p = (event.get("pathParameters") or {}).get("proxy", "")
    return [seg for seg in p.split("/") if seg]


def _method(event) -> str:
    return (event.get("httpMethod") or event.get("requestContext", {}).get("http", {}).get("method", "")).upper()


# ============================================================
# WEBHOOKS
# ============================================================

def _handle_telegram(event) -> dict:
    cfg = json.loads(os.environ.get("_TELEGRAM_CFG", "{}")) if False else None  # placeholder for tests
    from common import secrets
    tg = secrets.get_secret("telegram")
    header_secret = (event.get("headers") or {}).get("X-Telegram-Bot-Api-Secret-Token", "")
    if tg.get("webhook_secret") and header_secret != tg["webhook_secret"]:
        return _err(401, {"error": "unauthorized"})

    update = _body(event)
    msg = update.get("message") or update.get("edited_message") or {}
    text = msg.get("text", "")
    chat_id = str(msg.get("chat", {}).get("id", ""))
    from_user = msg.get("from", {})

    if not chat_id:
        return _ok({"ok": True})

    # /start <code> links the chat to a user. The code is the user's sub, short hash.
    if text.startswith("/start"):
        parts = text.split(maxsplit=1)
        if len(parts) == 2:
            user_sub = parts[1].strip()
            # Verify the code belongs to an existing user profile
            if db.get_profile(user_sub):
                from hands import telegram_hand
                telegram_hand.register_chat(user_sub, chat_id)
                return _ok({"ok": True})
        return _ok({"ok": True})

    # Regular message: map chat_id -> user_sub
    user_sub = db.get_global_link("telegram", chat_id)
    if not user_sub:
        return _ok({"ok": True})

    db.put_message(
        user_sub,
        f"tg-{update.get('update_id', int(time.time()))}",
        {"role": "user", "content": text, "source": "telegram", "chat_id": chat_id},
    )
    return _ok({"ok": True})


def _handle_whatsapp(event) -> dict:
    from common import secrets
    wa = secrets.get_secret("whatsapp")

    method = _method(event)
    if method == "GET":
        qs = event.get("queryStringParameters") or {}
        if qs.get("hub.verify_token") == wa.get("verify_token"):
            return {
                "statusCode": 200,
                "headers": {"Content-Type": "text/plain"},
                "body": qs.get("hub.challenge", ""),
            }
        return _err(403, {"error": "verify_failed"})

    # POST — verify signature
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8", errors="ignore")
    signature = (event.get("headers") or {}).get("X-Hub-Signature-256", "")
    expected = "sha256=" + hmac.new(
        wa["access_token"].encode(), raw.encode(), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return _err(401, {"error": "bad_signature"})

    data = json.loads(raw) if raw else {}
    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for m in value.get("messages", []):
                from_phone = m.get("from")
                text = (m.get("text") or {}).get("body", "")
                if not from_phone or not text:
                    continue
                # Find user by phone — global index written when the app connects
                user_sub = db.get_global_link("whatsapp", from_phone)
                if not user_sub:
                    continue
                from hands import whatsapp_hand
                whatsapp_hand.record_inbound(user_sub, from_phone, text)
    return _ok({"ok": True})


def _handle_razorpay(event) -> dict:
    from common import secrets
    cfg = secrets.get_secret("razorpay")
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8", errors="ignore")
    signature = (event.get("headers") or {}).get("X-Razorpay-Signature", "")

    expected = hmac.new(
        cfg["webhook_secret"].encode(), raw.encode(), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return _err(401, {"error": "bad_signature"})

    data = json.loads(raw) if raw else {}
    event_type = data.get("event", "")
    if event_type not in ("payment_link.paid", "payment.captured"):
        return _ok({"ok": True})

    entity = data.get("payload", {}).get("payment_link", {}).get("entity", {})
    reference_id = entity.get("reference_id")
    if not reference_id:
        return _ok({"ok": True})

    user_sub = db.get_global_link("razorpay", reference_id)
    if not user_sub:
        return _ok({"ok": True})

    db.put_message(
        user_sub,
        f"rzp-{int(time.time())}",
        {
            "role": "assistant",
            "content": f"Payment received — reference {reference_id} is paid.",
            "source": "razorpay",
            "reference_id": reference_id,
        },
    )
    db.put_activity(
        user_sub,
        uuid.uuid4().hex[:8],
        {"tool": "razorpay_webhook", "status": "paid", "input_summary": reference_id, "result": "payment_link.paid"},
    )
    return _ok({"ok": True})


# ============================================================
# AUTHENTICATED: HANDS SETTINGS / CONNECTIONS
# ============================================================

def _list_hands(user_sub: str) -> dict:
    settings = db.get_tool_settings(user_sub)
    enabled_map = settings.get("enabled", {})

    # Which hands have a stored connection?
    connected = {}
    for provider in ("google", "telegram", "whatsapp", "razorpay", "notion"):
        rec = db.get_oauth(user_sub, provider)
        if rec:
            connected[provider] = True
        elif provider == "telegram":
            connected["telegram"] = bool(db.get_global_link("telegram", user_sub))
        elif provider == "whatsapp":
            # Look for any whatsapp link that points to this user
            # We store reverse links on connect, so a direct lookup works.
            connected["whatsapp"] = bool(db.get_global_link("whatsapp_owner", user_sub))
        else:
            connected[provider] = False

    hands = []
    for tool in schemas.ALL_TOOLS:
        hand = schemas.TOOL_TO_HAND[tool["name"]]
        hands.append({
            "hand": hand,
            "enabled": enabled_map.get(hand, hand in schemas.DEFAULT_ENABLED_HANDS),
            "connected": connected.get(hand, hand in ("calculator", "ocr")),
        })

    # Deduplicate by hand
    seen = {}
    for h in hands:
        seen[h["hand"]] = h
    return {"hands": list(seen.values())}


def _toggle_hand(user_sub: str, body: dict) -> dict:
    hand = validation.require(body, "hand", kind=str)
    enabled = bool(body.get("enabled", False))
    if hand == "calculator" and not enabled:
        raise errors.ValidationError("calculator cannot be disabled (it enforces the no-arithmetic rule)")
    db.set_tool_enabled(user_sub, hand, enabled)
    return {"ok": True, "hand": hand, "enabled": enabled}


def _connect_google(user_sub: str, body: dict) -> dict:
    """Exchange the authorization code for tokens, store encrypted."""
    from common import secrets
    code = validation.require(body, "code", kind=str)
    redirect_uri = body.get("redirect_uri", "myapp://callback")

    cfg = secrets.get_secret("google")
    r = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "code": code,
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        },
        timeout=20,
    )
    if r.status_code != 200:
        raise errors.HandFailure(f"google token exchange: {r.status_code} {r.text[:200]}")

    tok = r.json()
    payload = {
        "access_token": tok["access_token"],
        "refresh_token": tok.get("refresh_token"),
        "expires_at": int(time.time()) + int(tok.get("expires_in", 3600)),
        "scopes": (tok.get("scope") or "").split(),
    }
    db.put_oauth(user_sub, "google", crypto.encrypt_json(payload), payload["scopes"])
    return {"ok": True, "provider": "google"}


def _connect_generic(user_sub: str, provider: str, body: dict) -> dict:
    if provider == "telegram":
        # The app should not directly register a chat — the user sends /start to the bot.
        raise errors.ValidationError("telegram: send /start to the bot with your code")

    if provider == "whatsapp":
        phone = validation.as_phone(body.get("phone", ""))
        db.put_global_link("whatsapp", phone, user_sub)
        db.put_global_link("whatsapp_owner", user_sub, phone)
        return {"ok": True, "provider": "whatsapp", "phone": phone}

    if provider == "razorpay":
        # Razorpay is server-wide credentials; the "connection" is just a flag.
        db.put_oauth(user_sub, "razorpay", crypto.encrypt_json({"connected": True}), [])
        return {"ok": True, "provider": "razorpay"}

    if provider == "notion":
        db.put_oauth(user_sub, "notion", crypto.encrypt_json({"connected": True}), [])
        return {"ok": True, "provider": "notion"}

    raise errors.ValidationError(f"unknown provider: {provider}")


def _disconnect(user_sub: str, provider: str) -> dict:
    db.delete_oauth(user_sub, provider)
    if provider == "telegram":
        link = db.get_global_link("telegram", user_sub)
        if link:
            db._tbl().delete_item(Key={"pk": "GLOBAL#telegram", "sk": f"KEY#{link}"})
        db._tbl().delete_item(Key={"pk": "GLOBAL#telegram", "sk": f"KEY#{user_sub}"})
    return {"ok": True, "provider": provider}


# ============================================================
# FILES (RAG)
# ============================================================

def _presigned_upload(user_sub: str, body: dict) -> dict:
    name = validation.trim_str(body.get("name", "file"), 200)
    content_type = body.get("content_type", "application/octet-stream")
    safe_name = "".join(c for c in name if c.isalnum() or c in "._-")[:80] or "file"
    key = f"users/{user_sub}/rag/{uuid.uuid4().hex[:12]}-{safe_name}"

    s3 = boto3.client("s3", region_name=config.region())
    url = s3.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": config.bucket_name(),
            "Key": key,
            "ContentType": content_type,
            "ServerSideEncryption": "AES256",
        },
        ExpiresIn=600,
    )
    return {"upload_url": url, "s3_key": key, "content_type": content_type}


def _ingest_file(user_sub: str, body: dict) -> dict:
    s3_key = validation.require(body, "s3_key", kind=str)
    if not s3_key.startswith(f"users/{user_sub}/rag/"):
        raise errors.ValidationError("s3_key must be under users/<you>/rag/")
    name = validation.trim_str(body.get("name", s3_key.rsplit("/", 1)[-1]), 200)
    doc_id = uuid.uuid4().hex[:12]

    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agent"))
    import rag  # noqa: E402

    result = rag.ingest_s3_object(user_sub, s3_key, doc_id, name)
    return {"ok": True, **result}


def _list_files(user_sub: str) -> dict:
    docs = db.list_rag_docs(user_sub)
    return {
        "files": [
            {
                "doc_id": d.get("doc_id"),
                "source_name": d.get("source_name"),
                "chunk_count": d.get("chunk_count"),
                "created_at": d.get("created_at"),
            }
            for d in docs
        ]
    }


def _delete_file(user_sub: str, doc_id: str) -> dict:
    n = db.delete_rag_doc(user_sub, doc_id)
    return {"ok": True, "doc_id": doc_id, "chunks_deleted": n}


# ============================================================
# MEMORY / ACTIVITY
# ============================================================

def _list_memory(user_sub: str) -> dict:
    return {"items": db.list_memory(user_sub)}


def _add_memory(user_sub: str, body: dict) -> dict:
    text = validation.require(body, "text", kind=str)
    tags = body.get("tags", [])
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agent"))
    import memory as memory_mod  # noqa: E402
    return memory_mod.remember(user_sub, text, tags)


def _delete_memory(user_sub: str, memory_id: str) -> dict:
    db.delete_memory(user_sub, memory_id)
    return {"ok": True}


def _list_activity(user_sub: str) -> dict:
    items = db.list_activity(user_sub, limit=200)
    return {
        "items": [
            {
                "ts": i.get("ts"),
                "tool": i.get("tool"),
                "status": i.get("status"),
                "input_summary": i.get("input_summary"),
                "result": i.get("result"),
            }
            for i in items
        ]
    }


# ============================================================
# ROUTER
# ============================================================

def handler(event, context):  # noqa: ANN001
    method = _method(event)
    parts = _path_parts(event)
    locale = "en"

    try:
        # Webhooks — no Cognito identity required
        if len(parts) >= 2 and parts[0] == "webhook":
            provider = parts[1]
            if provider == "telegram":
                return _handle_telegram(event)
            if provider == "whatsapp":
                return _handle_whatsapp(event)
            if provider == "razorpay":
                return _handle_razorpay(event)
            raise errors.NotFound(f"unknown webhook: {provider}")

        # Authenticated routes
        ident = auth.identity_from_event(event)
        body = _body(event)

        if parts == ["settings"] and method == "GET":
            return _ok(_list_hands(ident.sub))

        if parts == ["settings"] and method == "POST":
            return _ok(_toggle_hand(ident.sub, body))

        if len(parts) == 2 and parts[0] == "connect" and method == "POST":
            provider = parts[1]
            if provider == "google":
                return _ok(_connect_google(ident.sub, body))
            return _ok(_connect_generic(ident.sub, provider, body))

        if len(parts) == 2 and parts[0] == "connect" and method == "DELETE":
            return _ok(_disconnect(ident.sub, parts[1]))

        if parts == ["files", "upload-url"] and method == "POST":
            return _ok(_presigned_upload(ident.sub, body))

        if parts == ["files", "ingest"] and method == "POST":
            return _ok(_ingest_file(ident.sub, body))

        if parts == ["files"] and method == "GET":
            return _ok(_list_files(ident.sub))

        if len(parts) == 2 and parts[0] == "files" and method == "DELETE":
            return _ok(_delete_file(ident.sub, parts[1]))

        if parts == ["memory"] and method == "GET":
            return _ok(_list_memory(ident.sub))

        if parts == ["memory"] and method == "POST":
            return _ok(_add_memory(ident.sub, body))

        if len(parts) == 2 and parts[0] == "memory" and method == "DELETE":
            return _ok(_delete_memory(ident.sub, parts[1]))

        if parts == ["activity"] and method == "GET":
            return _ok(_list_activity(ident.sub))

        raise errors.NotFound(f"unknown route: {method} /{'/'.join(parts)}")

    except errors.AppError as e:
        status, payload = errors.to_error(e, locale)
        return _err(status, payload)
    except Exception as exc:  # noqa: BLE001
        logging_utils.log_error("tools.handler_failed", exc)
        _, payload = errors.to_error(exc, locale)
        return _err(500, payload)
