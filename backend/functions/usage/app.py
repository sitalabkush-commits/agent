"""Usage Lambda — GET /usage returns today/week/month totals for the caller."""
from __future__ import annotations

import json
import os
import sys

from common import auth, errors, logging_utils, validation

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "agent"))
import usage as usage_mod  # noqa: E402


def _ok(body) -> dict:
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def handler(event, context):  # noqa: ANN001
    try:
        ident = auth.identity_from_event(event)
        qs = event.get("queryStringParameters") or {}
        locale = validation.as_locale(qs.get("locale", "en"))
        summary = usage_mod.summarise(ident.sub)
        return _ok(summary)
    except errors.AppError as e:
        status, payload = errors.to_error(e, "en")
        return {
            "statusCode": status,
            "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
            "body": json.dumps(payload, ensure_ascii=False),
        }
    except Exception as exc:  # noqa: BLE001
        logging_utils.log_error("usage.handler_failed", exc)
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": "internal_error"}),
        }
