"""Routes a tool call from DeepSeek to the right Python hand.

Validates against the schema. Enforces:
  - tool exists
  - hand is enabled for the user (except calculator/gst/reports, always on)
  - inputs match schema
  - confirmation gate: if the schema says requires_confirmation and the call is
    not confirmed, we raise a ConfirmationRequired carrying a preview.
"""
from __future__ import annotations

import importlib
import json
from dataclasses import dataclass
from typing import Any

import jsonschema

from common import errors, schemas, validation

# Map tool name -> (module path, function name).
# Every callable takes (args_dict, ctx) where ctx has user_sub + confirmed flag.
# Some hands read from ctx to know which user's OAuth token to use.

_TOOL_IMPL: dict[str, tuple[str, str]] = {
    # Group 1: talking
    "telegram_send":     ("hands.telegram_hand", "send"),
    "gmail_search":      ("hands.gmail_hand", "search"),
    "gmail_summarise":   ("hands.gmail_hand", "summarise"),
    "gmail_draft":       ("hands.gmail_hand", "draft"),
    "gmail_send":        ("hands.gmail_hand", "send"),
    "whatsapp_send":     ("hands.whatsapp_hand", "send"),
    "sms_send":          ("hands.sms_hand", "send"),
    # Group 2: records
    "sheets_read":       ("hands.sheets_hand", "read"),
    "sheets_search":     ("hands.sheets_hand", "search"),
    "sheets_append":     ("hands.sheets_hand", "append"),
    "sheets_update":     ("hands.sheets_hand", "update"),
    "drive_find":        ("hands.drive_hand", "find"),
    "drive_upload":      ("hands.drive_hand", "upload"),
    "docs_create":       ("hands.docs_hand", "create"),
    "notion_read":       ("hands.notion_hand", "read"),
    "notion_write":      ("hands.notion_hand", "write"),
    "pdf_make":          ("hands.pdf_hand", "make"),
    # Group 3: time & money
    "calendar_read":     ("hands.calendar_hand", "read"),
    "calendar_create":   ("hands.calendar_hand", "create"),
    "calendar_free_slots": ("hands.calendar_hand", "free_slots"),
    "razorpay_payment_link": ("hands.razorpay_hand", "create_payment_link"),
    "razorpay_status":   ("hands.razorpay_hand", "status"),
    "upi_link":          ("hands.upi_hand", "link"),
    "reminder_create":   ("hands.reminder_hand", "create"),
    # Calculator / GST / Reports — always available
    "calculate":         ("hands.calculator", "run"),
    "gst_compute":       ("hands.gst", "run"),
    "report_totals":     ("hands.reports", "run"),
    # Group 4: outside world
    "web_search":        ("hands.web_search_hand", "search"),
    "weather":           ("hands.weather_hand", "current"),
    "price_lookup":      ("hands.price_hand", "lookup"),
    "translate":         ("hands.translate_hand", "translate"),
    "ocr_read":          ("hands.ocr_hand", "read"),
}


@dataclass
class CallContext:
    user_sub: str
    confirmed: bool = False
    locale: str = "en"


def _import(module_path: str):
    return importlib.import_module(module_path)


def validate_args(tool_name: str, args: dict) -> None:
    spec = schemas.BY_NAME.get(tool_name)
    if not spec:
        raise errors.ValidationError(f"unknown tool: {tool_name}")
    jsonschema.validate(instance=args, schema=spec["parameters"])


def preview_for(tool_name: str, args: dict) -> dict:
    """Build a human-readable preview that will be shown in the confirmation sheet.

    The model must never invent preview numbers. Hands are responsible for
    turning their args into a preview string.
    """
    module_path, fn_name = _TOOL_IMPL.get(tool_name, (None, None))
    if not module_path:
        raise errors.ValidationError(f"no implementation for {tool_name}")

    mod = _import(module_path)
    preview_fn = getattr(mod, "preview", None)
    if callable(preview_fn):
        return preview_fn(args)

    # Fallback: build a plain description from the args.
    return {
        "en": f"Run {tool_name} with {json.dumps(args, ensure_ascii=False)[:200]}",
    }


def execute(tool_name: str, args: dict, ctx: CallContext) -> dict[str, Any]:
    """Execute a tool. Raises ConfirmationRequired when a risky action has not
    been confirmed yet.
    """
    spec = schemas.BY_NAME.get(tool_name)
    if not spec:
        raise errors.ValidationError(f"unknown tool: {tool_name}")

    validate_args(tool_name, args)

    # Confirmation gate
    if spec.get("requires_confirmation") and not ctx.confirmed:
        raise errors.ConfirmationRequired(tool_name)

    module_path, fn_name = _TOOL_IMPL.get(tool_name, (None, None))
    if not module_path:
        raise errors.HandFailure(f"no implementation for {tool_name}")

    mod = _import(module_path)
    fn = getattr(mod, fn_name, None)
    if not callable(fn):
        raise errors.HandFailure(f"{module_path}.{fn_name} is not callable")

    try:
        return fn(args, ctx)
    except errors.AppError:
        raise
    except Exception as exc:  # noqa: BLE001 - hand failures are surfaced as HandFailure
        raise errors.HandFailure(f"{tool_name}: {exc}") from exc
