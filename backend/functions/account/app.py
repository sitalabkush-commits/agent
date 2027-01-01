"""Account Lambda — delete account and all data.

Routes:
  DELETE /account/delete   — deletes everything for the caller
  POST   /account/subscription   — record Google Play purchase token / verify

For DELETE we:
  1. Delete every DynamoDB item under USER#<sub>.
  2. Delete every S3 object under users/<sub>/.
  3. Delete the Cognito user (last, so retries can still find data).
"""
from __future__ import annotations

import base64
import json
import os
import time

import boto3

from common import auth, config, db, errors, logging_utils


def _ok(body) -> dict:
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def _delete_s3_prefix(user_sub: str) -> int:
    s3 = boto3.client("s3", region_name=config.region())
    bucket = config.bucket_name()
    prefix = f"users/{user_sub}/"
    n = 0
    paginator = s3.get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        objs = [{"Key": o["Key"]} for o in page.get("Contents", [])]
        if not objs:
            continue
        s3.delete_objects(Bucket=bucket, Delete={"Objects": objs})
        n += len(objs)
    return n


def _delete_cognito_user(user_sub: str) -> None:
    idp = boto3.client("cognito-idp", region_name=config.region())
    try:
        idp.admin_delete_user(UserPoolId=config.user_pool_id(), Username=user_sub)
    except idp.exceptions.UserNotFoundException:
        pass


def _delete_account(user_sub: str) -> dict:
    deleted_items = db.delete_all_for_user(user_sub)
    deleted_objects = _delete_s3_prefix(user_sub)
    # Clear any global links that pointed at this user
    tbl = db._tbl()
    for kind, sk_prefix in (
        ("telegram", "KEY#"),
        ("whatsapp", "KEY#"),
        ("whatsapp_owner", "KEY#"),
        ("razorpay", "KEY#"),
        ("reminder", "KEY#"),
    ):
        r = tbl.query(
            KeyConditionExpression="pk = :pk AND begins_with(sk, :p)",
            ExpressionAttributeValues={":pk": f"GLOBAL#{kind}", ":p": sk_prefix},
        )
        for item in r.get("Items", []):
            if item.get("user_sub") == user_sub:
                tbl.delete_item(Key={"pk": item["pk"], "sk": item["sk"]})
    _delete_cognito_user(user_sub)
    logging_utils.log("account.deleted", items=deleted_items, objects=deleted_objects)
    return {"ok": True, "items_deleted": deleted_items, "objects_deleted": deleted_objects}


def _play_access_token() -> str:
    """Server-side OAuth token for the Google Play Developer API.

    Uses a service-account JSON stored in Secrets Manager (never sent by the
    client). Signs a JWT with `cryptography` and exchanges it via `requests`.
    """
    import requests
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding

    from common import secrets as secrets_mod

    sa = secrets_mod.get_secret(os.environ.get("PLAY_SA_SECRET", "multi-hand-agent/google-play"))

    def b64(raw: bytes) -> bytes:
        return base64.urlsafe_b64encode(raw).rstrip(b"=")

    now = int(time.time())
    header = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claims = b64(json.dumps({
        "iss": sa["client_email"],
        "scope": "https://www.googleapis.com/auth/androidpublisher",
        "aud": "https://oauth2.googleapis.com/token",
        "iat": now,
        "exp": now + 3600,
    }).encode())
    signing_input = header + b"." + claims
    key = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
    signature = key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    assertion = (signing_input + b"." + b64(signature)).decode()
    resp = requests.post(
        "https://oauth2.googleapis.com/token",
        data={"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": assertion},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def _verify_play_purchase(user_sub: str, body: dict) -> dict:
    """Verify a Google Play subscription purchase and update our record.

    In production set env `PLAY_PACKAGE_NAME` (e.g. com.yourco.multihand).
    For local development only, `PLAY_VERIFY=off` (or no package name) accepts
    the receipt without calling Google.
    """
    import urllib.request

    product_id = body.get("product_id", "")
    purchase_token = body.get("purchase_token", "")
    if not product_id or not purchase_token:
        raise errors.ValidationError("product_id and purchase_token required")

    verify = os.environ.get("PLAY_VERIFY", "on").lower() != "off"
    package_name = os.environ.get("PLAY_PACKAGE_NAME", "")

    if verify and package_name:
        try:
            access_token = _play_access_token()
            url = (
                "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/"
                f"{package_name}/purchases/subscriptionsv2/tokens/{purchase_token}"
            )
            req = urllib.request.Request(url, headers={"Authorization": f"Bearer {access_token}"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read())
        except Exception as exc:  # noqa: BLE001
            raise errors.HandFailure(f"play verify: {exc}") from exc

        state = data.get("subscriptionState", "")
        if state not in ("SUBSCRIPTION_STATE_ACTIVE", "SUBSCRIPTION_STATE_IN_GRACE_PERIOD"):
            raise errors.ValidationError(f"play: subscription not active ({state})")

        period_end = 0
        line_items = data.get("lineItems", [])
        expiry = line_items[0].get("expiryTime") if line_items else None
        if expiry:
            from datetime import datetime
            period_end = int(datetime.fromisoformat(expiry.replace("Z", "+00:00")).timestamp())
    else:
        # Development fallback: 30-day active window
        period_end = int(time.time()) + 30 * 86400

    db.put_subscription(user_sub, {
        "status": "active",
        "product_id": product_id,
        "purchase_token": purchase_token[:500],
        "period_end": period_end,
        "updated_at": int(time.time()),
    })
    return {"ok": True, "status": "active", "period_end": period_end}


def _start_trial(user_sub: str) -> dict:
    """Start the 7-day trial once. Server-side check."""
    sub = db.get_subscription(user_sub)
    if sub and sub.get("trial_started_at"):
        return {"ok": True, "status": sub.get("status"), "already_started": True}
    trial_days = int(config.subscription_config().get("trial_days", 7))
    now = int(time.time())
    end = now + trial_days * 86400
    db.put_subscription(user_sub, {
        "status": "trialing",
        "trial_started_at": now,
        "trial_ends_at": end,
        "updated_at": now,
    })
    return {"ok": True, "status": "trialing", "trial_ends_at": end}


def handler(event, context):  # noqa: ANN001
    try:
        ident = auth.identity_from_event(event)
        method = (event.get("httpMethod") or "").upper()
        path = event.get("path", "")
        parts = [s for s in path.split("/") if s]

        if parts and parts[-1] == "delete" and method == "DELETE":
            return _ok(_delete_account(ident.sub))

        body_raw = event.get("body") or "{}"
        if event.get("isBase64Encoded"):
            body_raw = base64.b64decode(body_raw).decode("utf-8", errors="ignore")
        body = json.loads(body_raw) if body_raw else {}

        if parts and parts[-1] == "subscription" and method == "POST":
            if body.get("action") == "start_trial":
                return _ok(_start_trial(ident.sub))
            return _ok(_verify_play_purchase(ident.sub, body))

        if len(parts) >= 2 and parts[-1] == "restore" and method == "POST":
            # Called after a fresh install with the purchase token from Google Play.
            return _ok(_verify_play_purchase(ident.sub, body))

        if parts and parts[-1] == "subscription" and method == "GET":
            sub = db.get_subscription(ident.sub) or {"status": "none"}
            return _ok(sub)

        raise errors.NotFound(f"unknown route: {method} {path}")

    except errors.AppError as e:
        status, payload = errors.to_error(e, "en")
        return {
            "statusCode": status,
            "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
            "body": json.dumps(payload),
        }
    except Exception as exc:  # noqa: BLE001
        logging_utils.log_error("account.handler_failed", exc)
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": "internal_error"}),
        }
