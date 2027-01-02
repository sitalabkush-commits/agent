"""Google Sheets hand — read, search, append, update."""
from __future__ import annotations

import requests

from common import errors
from hands import gmail_hand  # reuse Google token refresh

_BASE = "https://sheets.googleapis.com/v4/spreadsheets"


def _headers(user_sub: str) -> dict:
    return {"Authorization": f"Bearer {gmail_hand._access_token(user_sub)}"}


def read(args: dict, ctx) -> dict:
    sid = args["spreadsheet_id"]
    rng = args["range"]
    r = requests.get(
        f"{_BASE}/{sid}/values/{rng}",
        headers=_headers(ctx.user_sub),
        timeout=20,
    )
    if r.status_code != 200:
        raise errors.HandFailure(f"sheets read: {r.status_code} {r.text[:200]}")
    data = r.json()
    return {
        "range": data.get("range"),
        "rows": data.get("values", []),
        "row_count": len(data.get("values", [])),
    }


def search(args: dict, ctx) -> dict:
    sid = args["spreadsheet_id"]
    sheet = args["sheet_name"]
    column = args["column"]
    value = args["value"]

    r = requests.get(
        f"{_BASE}/{sid}/values/{sheet}!{column}:{column}",
        headers=_headers(ctx.user_sub),
        timeout=20,
    )
    if r.status_code != 200:
        raise errors.HandFailure(f"sheets search: {r.status_code}")
    values = r.json().get("values", [])

    matches = []
    for i, row in enumerate(values):
        if row and str(row[0]).strip().lower() == str(value).strip().lower():
            matches.append({"row_index": i + 1, "value": row[0]})

    return {"matches": matches, "count": len(matches)}


def append(args: dict, ctx) -> dict:
    sid = args["spreadsheet_id"]
    rng = args["range"]
    values = args["values"]
    r = requests.post(
        f"{_BASE}/{sid}/values/{rng}:append",
        headers=_headers(ctx.user_sub),
        params={"valueInputOption": "USER_ENTERED", "insertDataOption": "INSERT_ROWS"},
        json={"values": [values]},
        timeout=20,
    )
    if r.status_code not in (200, 201):
        raise errors.HandFailure(f"sheets append: {r.status_code} {r.text[:200]}")
    return {"ok": True, "range": r.json().get("updates", {}).get("updatedRange")}


def update(args: dict, ctx) -> dict:
    sid = args["spreadsheet_id"]
    rng = args["range"]
    values = args["values"]
    r = requests.put(
        f"{_BASE}/{sid}/values/{rng}",
        headers=_headers(ctx.user_sub),
        params={"valueInputOption": "USER_ENTERED"},
        json={"values": [values]},
        timeout=20,
    )
    if r.status_code != 200:
        raise errors.HandFailure(f"sheets update: {r.status_code} {r.text[:200]}")
    return {"ok": True, "updated": r.json().get("updatedCells")}


def preview(args: dict) -> dict:
    if "values" in args:
        vals = ", ".join(str(v) for v in args["values"][:8])
        return {
            "en": f"Write to sheet {args.get('spreadsheet_id', '')[:12]}… at {args.get('range', '')}: {vals}",
        }
    return {
        "en": f"Update sheet {args.get('spreadsheet_id', '')[:12]}…",
    }
