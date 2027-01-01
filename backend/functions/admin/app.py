"""Admin Lambda — GET /admin/overview (owner-only).

Owner = email in ADMIN_EMAILS env var. Returns:
  - total cost today / this month
  - cost per user
  - cost per tool
  - user count
  - active subscriptions
"""
from __future__ import annotations

import datetime as dt
import json

from common import auth, errors, logging_utils


def _ok(body) -> dict:
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def _scan_usage(day_prefix: str = "USAGE#") -> list[dict]:
    from common import db
    tbl = db._tbl()
    out: list[dict] = []
    kwargs = {
        "FilterExpression": "begins_with(sk, :p)",
        "ExpressionAttributeValues": {":p": day_prefix},
    }
    while True:
        r = tbl.scan(**kwargs)
        out.extend(r.get("Items", []))
        if "LastEvaluatedKey" not in r:
            break
        kwargs["ExclusiveStartKey"] = r["LastEvaluatedKey"]
    return out


def _overview() -> dict:
    from common import db

    today = dt.datetime.utcnow().strftime("%Y-%m-%d")
    month = dt.datetime.utcnow().strftime("%Y-%m")
    month_prefix = f"USAGE#MONTH#{month}"

    # Scan month rows (one per user)
    month_rows = _scan_usage(month_prefix)
    day_rows = _scan_usage(f"USAGE#{today}")

    per_user: dict[str, float] = {}
    per_tool: dict[str, float] = {}
    total_cost_month = 0.0
    total_calls_month = 0
    total_cost_today = 0.0

    for row in month_rows:
        sub = row["pk"].replace("USER#", "")
        cost = float(row.get("cost_inr", 0.0))
        per_user[sub] = round(cost, 4)
        total_cost_month += cost
        total_calls_month += int(row.get("calls", 0))
        tool_costs = row.get("tool_costs") or {}
        for tool, tcost in tool_costs.items():
            per_tool[tool] = round(per_tool.get(tool, 0.0) + float(tcost), 4)

    for row in day_rows:
        total_cost_today += float(row.get("cost_inr", 0.0))

    # Count subscriptions
    subs = 0
    profiles = 0
    tbl = db._tbl()
    r = tbl.scan(FilterExpression="sk = :s", ExpressionAttributeValues={":s": "SUB#self"})
    for item in r.get("Items", []):
        if item.get("status") == "active":
            subs += 1
    r2 = tbl.scan(FilterExpression="sk = :p", ExpressionAttributeValues={":p": "PROFILE#self"})
    profiles = len(r2.get("Items", []))

    top_users = sorted(per_user.items(), key=lambda kv: kv[1], reverse=True)[:20]
    top_tools = sorted(per_tool.items(), key=lambda kv: kv[1], reverse=True)[:20]

    return {
        "month": month,
        "total_cost_month_inr": round(total_cost_month, 2),
        "total_cost_today_inr": round(total_cost_today, 2),
        "total_calls_month": total_calls_month,
        "user_count": profiles,
        "active_subscriptions": subs,
        "top_users": [{"user": u, "cost_inr": c} for u, c in top_users],
        "top_tools": [{"tool": t, "cost_inr": c} for t, c in top_tools],
    }


def handler(event, context):  # noqa: ANN001
    try:
        ident = auth.identity_from_event(event)
        if not auth.is_admin(ident.email):
            raise errors.AppError("not_admin")
        return _ok(_overview())
    except errors.AppError as e:
        if e.detail == "not_admin":
            return {
                "statusCode": 403,
                "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
                "body": json.dumps({"error": "forbidden"}),
            }
        status, payload = errors.to_error(e, "en")
        return {
            "statusCode": status,
            "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
            "body": json.dumps(payload),
        }
    except Exception as exc:  # noqa: BLE001
        logging_utils.log_error("admin.handler_failed", exc)
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": "internal_error"}),
        }
