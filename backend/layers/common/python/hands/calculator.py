"""Safe arithmetic evaluator.

The model must ALWAYS call `calculate` for arithmetic. This module is the only
place that evaluates expressions. It never uses `eval`; it parses with the
`ast` module and allows only arithmetic nodes.

Supported:
  +  -  *  /  //  %  **  unary -
  parentheses
  decimals (Decimal)
  "12% of 500", "500 + 18%", "10% off 900"
"""
from __future__ import annotations

import ast
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

PAISE = Decimal("0.01")


def _round(d: Decimal) -> Decimal:
    return d.quantize(PAISE, rounding=ROUND_HALF_UP)


def _preprocess(expr: str) -> str:
    """Rewrite percentage patterns into plain arithmetic.

    Patterns handled:
      "12% of 500"        -> (12/100) * 500
      "500 + 18%"         -> 500 + (500 * 18/100)
      "500 - 10%"         -> 500 - (500 * 10/100)
      "10% off 900"       -> 900 - (900 * 10/100)
      standalone "12%"    -> (12/100)
    """
    import re

    s = expr.strip().replace(",", "")

    # "X% off Y"
    s = re.sub(
        r"(\d+(?:\.\d+)?)\s*%\s*off\s*(\d+(?:\.\d+)?)",
        r"(\2 - (\2 * \1 / 100))",
        s,
        flags=re.IGNORECASE,
    )
    # "X% of Y"
    s = re.sub(
        r"(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)",
        r"((\1 / 100) * \2)",
        s,
        flags=re.IGNORECASE,
    )
    # "A + X%" or "A - X%"
    s = re.sub(
        r"(\d+(?:\.\d+)?)\s*([+\-])\s*(\d+(?:\.\d+)?)\s*%",
        lambda m: f"{m.group(1)} {m.group(2)} ({m.group(1)} * {m.group(3)} / 100)",
        s,
    )
    # standalone "X%" at the end or alone -> fraction
    s = re.sub(r"(?<![\w.])(\d+(?:\.\d+)?)\s*%(?!\w)", r"(\1 / 100)", s)
    return s


_ALLOWED_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Constant,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.FloorDiv,
    ast.Mod,
    ast.Pow,
    ast.USub,
    ast.UAdd,
    ast.Load,
)


def _validate(node: ast.AST) -> None:
    for n in ast.walk(node):
        if not isinstance(n, _ALLOWED_NODES):
            raise ValueError(f"Unsupported expression element: {type(n).__name__}")


def calculate(expression: str) -> dict[str, Any]:
    """Evaluate `expression`. Returns {value: str, decimal: Decimal}."""
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("empty expression")

    pre = _preprocess(expression)
    try:
        tree = ast.parse(pre, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"cannot parse: {e}") from e

    _validate(tree)

    # Evaluate ourselves with Decimal so we never touch float.
    value = _eval(tree.body)
    value = _round(value)
    return {
        "value": f"{value:.2f}",
        "decimal": value,
    }


def _eval(node: ast.AST) -> Decimal:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int,)):
            return Decimal(node.value)
        if isinstance(node.value, float):
            # Convert via repr to avoid float artefacts
            return Decimal(repr(node.value))
        if isinstance(node.value, str):
            # Should not happen in an expression, but be defensive
            return Decimal(node.value)
        raise ValueError("only numeric constants allowed")

    if isinstance(node, ast.UnaryOp):
        v = _eval(node.operand)
        if isinstance(node.op, ast.USub):
            return -v
        if isinstance(node.op, ast.UAdd):
            return v
        raise ValueError("unsupported unary op")

    if isinstance(node, ast.BinOp):
        left = _eval(node.left)
        right = _eval(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise ValueError("division by zero")
            return left / right
        if isinstance(node.op, ast.FloorDiv):
            if right == 0:
                raise ValueError("division by zero")
            return left // right
        if isinstance(node.op, ast.Mod):
            if right == 0:
                raise ValueError("division by zero")
            return left % right
        if isinstance(node.op, ast.Pow):
            # Guard against enormous exponents
            if right > Decimal("1000"):
                raise ValueError("exponent too large")
            return left ** right
        raise ValueError("unsupported binary op")

    raise ValueError(f"unsupported node: {type(node).__name__}")


def run(args: dict, ctx=None) -> dict[str, Any]:
    """Tool-router entry point: (args, ctx) -> JSON-safe result."""
    return {"value": calculate(args["expression"])["value"]}
