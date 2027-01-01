"""Money helpers. All arithmetic lives here and in hands/calculator.py.

Rules:
- Never use floats for money. Parse to Decimal, round with ROUND_HALF_UP.
- Format for output using Indian grouping (lakh/crore) when needed.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

PAISE = Decimal("0.01")


def to_decimal(value) -> Decimal:
    """Parse common inputs: '500', 500, '₹500', '500.50', '1,20,000'."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int,)):
        return Decimal(value)
    if isinstance(value, float):
        return Decimal(str(value))
    if not isinstance(value, str):
        raise InvalidOperation(f"Cannot parse money from {type(value).__name__}")
    cleaned = (
        value.strip()
        .replace("₹", "")
        .replace("Rs.", "")
        .replace("Rs", "")
        .replace("INR", "")
        .replace(",", "")
        .replace(" ", "")
    )
    if cleaned == "" or cleaned == "-":
        raise InvalidOperation("Empty money string")
    return Decimal(cleaned)


def round2(value: Decimal) -> Decimal:
    return value.quantize(PAISE, rounding=ROUND_HALF_UP)


def add(*values) -> Decimal:
    total = Decimal("0")
    for v in values:
        total += to_decimal(v)
    return round2(total)


def sub(a, b) -> Decimal:
    return round2(to_decimal(a) - to_decimal(b))


def mul(a, b) -> Decimal:
    return round2(to_decimal(a) * to_decimal(b))


def percent_of(amount, pct) -> Decimal:
    return round2(to_decimal(amount) * to_decimal(pct) / Decimal("100"))


def format_inr(value, with_symbol: bool = True) -> str:
    """Indian grouping: 1,20,000.50."""
    d = round2(to_decimal(value))
    sign = "-" if d < 0 else ""
    s = f"{abs(d):.2f}"
    rupees, paise = s.split(".")
    # Indian grouping
    if len(rupees) > 3:
        last3 = rupees[-3:]
        rest = rupees[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        grouped = ",".join(groups) + "," + last3
    else:
        grouped = rupees
    body = f"{grouped}.{paise}"
    return (f"₹{sign}{body}" if with_symbol else f"{sign}{body}")
