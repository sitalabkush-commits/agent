"""GST computation. All math lives here.

GST slabs in India: 0, 5, 12, 18, 28.
For intra-state sales, split into CGST + SGST (half each).
For inter-state, single IGST.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from common import money

VALID_RATES = (0, 5, 12, 18, 28)
PAISE = Decimal("0.01")


def _r(d: Decimal) -> Decimal:
    return d.quantize(PAISE, rounding=ROUND_HALF_UP)


def compute_gst(amount: float | int | str, rate_pct: float | int, *, inclusive: bool = False) -> dict[str, Any]:
    """Compute GST.

    If `inclusive=True`, `amount` already includes GST and we back it out.
    Otherwise `amount` is the base (pre-tax) value.
    """
    rate = Decimal(str(rate_pct))
    if int(rate) not in VALID_RATES or rate != int(rate):
        raise ValueError(f"Unsupported GST rate: {rate_pct}. Valid: {VALID_RATES}")

    amt = money.to_decimal(amount)

    if inclusive:
        base = _r(amt * Decimal("100") / (Decimal("100") + rate))
        tax = _r(amt - base)
        total = _r(amt)
    else:
        base = _r(amt)
        tax = _r(amt * rate / Decimal("100"))
        total = _r(base + tax)

    half = _r(tax / Decimal("2"))
    # Reconcile rounding on odd paise: CGST = half, SGST = tax - half
    sgst = _r(tax - half)
    cgst = half
    igst = tax

    return {
        "base": f"{base:.2f}",
        "rate_pct": int(rate),
        "tax": f"{tax:.2f}",
        "total": f"{total:.2f}",
        "cgst": f"{cgst:.2f}",
        "sgst": f"{sgst:.2f}",
        "igst": f"{igst:.2f}",
        "inclusive": inclusive,
        # Convenience for the model — never recompute these.
        "base_formatted": money.format_inr(base),
        "tax_formatted": money.format_inr(tax),
        "total_formatted": money.format_inr(total),
        "cgst_formatted": money.format_inr(cgst),
        "sgst_formatted": money.format_inr(sgst),
        "igst_formatted": money.format_inr(igst),
    }


def run(args: dict, ctx=None) -> dict[str, Any]:
    """Tool-router entry point: (args, ctx) -> result."""
    return compute_gst(args["amount"], args["rate_pct"], inclusive=bool(args.get("inclusive", False)))
