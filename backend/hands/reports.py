"""Aggregate numbers from rows. All arithmetic here, none in the model."""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from common import money

PAISE = Decimal("0.01")


def _r(d: Decimal) -> Decimal:
    return d.quantize(PAISE, rounding=ROUND_HALF_UP)


def _coerce(value: Any) -> Decimal:
    if value is None or value == "":
        return Decimal("0")
    if isinstance(value, bool):
        return Decimal(int(value))
    if isinstance(value, Decimal):
        return value
    try:
        return money.to_decimal(value)
    except Exception:
        return Decimal("0")


def totals(
    rows: list[dict],
    value_field: str,
    group_field: str | None = None,
) -> dict[str, Any]:
    """Sum `value_field` across `rows`. If `group_field` is given, also return
    per-group sums. Returns ready-to-quote strings and totals.
    """
    if not isinstance(rows, list):
        raise ValueError("rows must be a list")

    grand = Decimal("0")
    count = 0
    groups: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    group_counts: dict[str, int] = defaultdict(int)

    for row in rows:
        if not isinstance(row, dict):
            continue
        v = _coerce(row.get(value_field))
        grand += v
        count += 1
        if group_field is not None:
            g = str(row.get(group_field, "unknown"))
            groups[g] += v
            group_counts[g] += 1

    grand = _r(grand)
    out: dict[str, Any] = {
        "total": f"{grand:.2f}",
        "total_formatted": money.format_inr(grand),
        "row_count": count,
        "value_field": value_field,
    }
    if group_field is not None:
        out["group_field"] = group_field
        out["groups"] = [
            {
                "key": k,
                "total": f"{_r(v):.2f}",
                "total_formatted": money.format_inr(_r(v)),
                "row_count": group_counts[k],
            }
            for k, v in sorted(groups.items(), key=lambda kv: kv[0])
        ]
    return out


def count_rows(rows: list[dict]) -> dict[str, Any]:
    return {"row_count": len(rows)}


def run(args: dict, ctx=None) -> dict[str, Any]:
    """Tool-router entry point: (args, ctx) -> result."""
    return totals(args["rows"], args["value_field"], args.get("group_field"))
