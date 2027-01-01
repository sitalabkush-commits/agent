"""JSON schemas for hand tool calls.

Each tool has a name and a JSON-schema `parameters` block. These are what the
agent Lambda sends to DeepSeek as `tools=[...]`. The schemas are also what
`tool_router.validate_call()` checks against with jsonschema.

Grouped by hand family. A user's enabled hands filter which schemas are
exposed on a given turn.
"""
from __future__ import annotations

# --- Group 1: talking ---

TELEGRAM_SEND = {
    "name": "telegram_send",
    "description": "Send a message on Telegram to a chat the user has connected. Requires confirmation.",
    "parameters": {
        "type": "object",
        "properties": {
            "chat_id": {"type": "string", "description": "Telegram chat id, or 'self' for the user's own connected chat."},
            "text": {"type": "string", "minLength": 1, "maxLength": 4096},
        },
        "required": ["text"],
        "additionalProperties": False,
    },
    "requires_confirmation": True,
}

GMAIL_SEARCH = {
    "name": "gmail_search",
    "description": "Search Gmail and return short snippets (no bodies unless requested). Read-only.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "minLength": 1},
            "max_results": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5},
        },
        "required": ["query"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

GMAIL_SUMMARISE = {
    "name": "gmail_summarise",
    "description": "Summarise the latest N messages matching a query.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {"type": "string"},
            "max_results": {"type": "integer", "minimum": 1, "maximum": 10, "default": 5},
        },
        "required": ["query"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

GMAIL_DRAFT = {
    "name": "gmail_draft",
    "description": "Create a draft email (does not send). Requires confirmation before sending.",
    "parameters": {
        "type": "object",
        "properties": {
            "to": {"type": "string"},
            "subject": {"type": "string"},
            "body": {"type": "string"},
        },
        "required": ["to", "subject", "body"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

GMAIL_SEND = {
    "name": "gmail_send",
    "description": "Send an email. Requires confirmation.",
    "parameters": {
        "type": "object",
        "properties": {
            "to": {"type": "string"},
            "subject": {"type": "string"},
            "body": {"type": "string"},
        },
        "required": ["to", "subject", "body"],
        "additionalProperties": False,
    },
    "requires_confirmation": True,
}

WHATSAPP_SEND = {
    "name": "whatsapp_send",
    "description": "Send a WhatsApp message via Business Cloud API. Uses a template if outside 24h window. Requires confirmation.",
    "parameters": {
        "type": "object",
        "properties": {
            "to": {"type": "string", "description": "E.164 phone number"},
            "text": {"type": "string"},
            "template": {"type": "string", "description": "Template name if outside 24h window"},
            "template_params": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["to"],
        "additionalProperties": False,
    },
    "requires_confirmation": True,
}

SMS_SEND = {
    "name": "sms_send",
    "description": "Send an SMS via AWS SNS. Requires confirmation.",
    "parameters": {
        "type": "object",
        "properties": {
            "to": {"type": "string", "description": "E.164 phone"},
            "text": {"type": "string", "maxLength": 1600},
        },
        "required": ["to", "text"],
        "additionalProperties": False,
    },
    "requires_confirmation": True,
}

# --- Group 2: records ---

SHEETS_READ = {
    "name": "sheets_read",
    "description": "Read rows from a Google Sheet range.",
    "parameters": {
        "type": "object",
        "properties": {
            "spreadsheet_id": {"type": "string"},
            "range": {"type": "string", "description": "A1 notation e.g. 'Sheet1!A1:F'"},
        },
        "required": ["spreadsheet_id", "range"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

SHEETS_SEARCH = {
    "name": "sheets_search",
    "description": "Find rows matching a value in a column.",
    "parameters": {
        "type": "object",
        "properties": {
            "spreadsheet_id": {"type": "string"},
            "sheet_name": {"type": "string"},
            "column": {"type": "string", "description": "A1 column letter"},
            "value": {"type": "string"},
        },
        "required": ["spreadsheet_id", "sheet_name", "column", "value"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

SHEETS_APPEND = {
    "name": "sheets_append",
    "description": "Append a row to a sheet. Requires confirmation.",
    "parameters": {
        "type": "object",
        "properties": {
            "spreadsheet_id": {"type": "string"},
            "range": {"type": "string"},
            "values": {"type": "array", "items": {"type": ["string", "number", "boolean"]}},
        },
        "required": ["spreadsheet_id", "range", "values"],
        "additionalProperties": False,
    },
    "requires_confirmation": True,
}

SHEETS_UPDATE = {
    "name": "sheets_update",
    "description": "Update specific cells in a sheet. Requires confirmation.",
    "parameters": {
        "type": "object",
        "properties": {
            "spreadsheet_id": {"type": "string"},
            "range": {"type": "string"},
            "values": {"type": "array", "items": {"type": ["string", "number", "boolean"]}},
        },
        "required": ["spreadsheet_id", "range", "values"],
        "additionalProperties": False,
    },
    "requires_confirmation": True,
}

DRIVE_FIND = {
    "name": "drive_find",
    "description": "Find a file in Google Drive by name.",
    "parameters": {
        "type": "object",
        "properties": {
            "name_contains": {"type": "string"},
            "max_results": {"type": "integer", "minimum": 1, "maximum": 10, "default": 5},
        },
        "required": ["name_contains"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

DRIVE_UPLOAD = {
    "name": "drive_upload",
    "description": "Upload a file (from S3 path) to Google Drive. Requires confirmation.",
    "parameters": {
        "type": "object",
        "properties": {
            "s3_key": {"type": "string"},
            "name": {"type": "string"},
            "mime_type": {"type": "string"},
        },
        "required": ["s3_key", "name", "mime_type"],
        "additionalProperties": False,
    },
    "requires_confirmation": True,
}

DOCS_CREATE = {
    "name": "docs_create",
    "description": "Create a Google Doc with title and body. Requires confirmation.",
    "parameters": {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "body": {"type": "string"},
        },
        "required": ["title", "body"],
        "additionalProperties": False,
    },
    "requires_confirmation": True,
}

NOTION_READ = {
    "name": "notion_read",
    "description": "Read a Notion page by id.",
    "parameters": {
        "type": "object",
        "properties": {"page_id": {"type": "string"}},
        "required": ["page_id"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

NOTION_WRITE = {
    "name": "notion_write",
    "description": "Create or update a Notion page. Requires confirmation.",
    "parameters": {
        "type": "object",
        "properties": {
            "page_id": {"type": "string"},
            "parent_id": {"type": "string"},
            "title": {"type": "string"},
            "content": {"type": "string"},
        },
        "additionalProperties": False,
    },
    "requires_confirmation": True,
}

PDF_MAKE = {
    "name": "pdf_make",
    "description": "Create a PDF bill/receipt/report from structured data. Returns an S3 key.",
    "parameters": {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "kind": {"type": "string", "enum": ["bill", "receipt", "report"]},
            "rows": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "label": {"type": "string"},
                        "qty": {"type": "number"},
                        "rate": {"type": "number"},
                    },
                    "required": ["label"],
                },
            },
            "totals": {"type": "object"},
            "notes": {"type": "string"},
        },
        "required": ["title", "kind", "rows"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

# --- Group 3: time and money ---

CALENDAR_READ = {
    "name": "calendar_read",
    "description": "List events in a time window.",
    "parameters": {
        "type": "object",
        "properties": {
            "start_iso": {"type": "string"},
            "end_iso": {"type": "string"},
            "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20},
        },
        "required": ["start_iso", "end_iso"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

CALENDAR_CREATE = {
    "name": "calendar_create",
    "description": "Create a calendar event. Requires confirmation.",
    "parameters": {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "start_iso": {"type": "string"},
            "end_iso": {"type": "string"},
            "description": {"type": "string"},
        },
        "required": ["title", "start_iso", "end_iso"],
        "additionalProperties": False,
    },
    "requires_confirmation": True,
}

CALENDAR_FREE_SLOTS = {
    "name": "calendar_free_slots",
    "description": "Find free slots in a time window given a meeting length in minutes.",
    "parameters": {
        "type": "object",
        "properties": {
            "start_iso": {"type": "string"},
            "end_iso": {"type": "string"},
            "duration_min": {"type": "integer", "minimum": 15, "maximum": 480, "default": 60},
        },
        "required": ["start_iso", "end_iso"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

RAZORPAY_PAYMENT_LINK = {
    "name": "razorpay_payment_link",
    "description": "Create a Razorpay payment link. Requires confirmation.",
    "parameters": {
        "type": "object",
        "properties": {
            "amount_inr": {"type": "number", "minimum": 1},
            "description": {"type": "string"},
            "customer_name": {"type": "string"},
            "phone": {"type": "string"},
            "email": {"type": "string"},
            "reference_id": {"type": "string"},
        },
        "required": ["amount_inr", "description"],
        "additionalProperties": False,
    },
    "requires_confirmation": True,
}

RAZORPAY_STATUS = {
    "name": "razorpay_status",
    "description": "Check payment status for a reference id.",
    "parameters": {
        "type": "object",
        "properties": {"reference_id": {"type": "string"}},
        "required": ["reference_id"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

UPI_LINK = {
    "name": "upi_link",
    "description": "Generate a UPI payment link and QR payload by code.",
    "parameters": {
        "type": "object",
        "properties": {
            "vpa": {"type": "string"},
            "name": {"type": "string"},
            "amount_inr": {"type": "number", "minimum": 1},
            "note": {"type": "string"},
        },
        "required": ["vpa", "name", "amount_inr"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

REMINDER_CREATE = {
    "name": "reminder_create",
    "description": "Create a scheduled reminder. Requires confirmation.",
    "parameters": {
        "type": "object",
        "properties": {
            "when_iso": {"type": "string"},
            "what": {"type": "string"},
            "recurrence": {"type": "string", "enum": ["once", "daily", "weekly", "monthly"], "default": "once"},
        },
        "required": ["when_iso", "what"],
        "additionalProperties": False,
    },
    "requires_confirmation": True,
}

# --- Calculator / GST / Reports (mandatory, always available) ---

CALCULATE = {
    "name": "calculate",
    "description": "Compute an arithmetic expression. ALWAYS use this for any sum, difference, product, percentage, or tax.",
    "parameters": {
        "type": "object",
        "properties": {
            "expression": {"type": "string", "description": "Arithmetic using + - * / ( ) and percentages like '12% of 500'."},
        },
        "required": ["expression"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

GST_COMPUTE = {
    "name": "gst_compute",
    "description": "Compute GST given amount and rate. Returns tax split (CGST/SGST/IGST) and total.",
    "parameters": {
        "type": "object",
        "properties": {
            "amount": {"type": "number"},
            "rate_pct": {"type": "number", "enum": [0, 5, 12, 18, 28]},
            "inclusive": {"type": "boolean", "default": False},
        },
        "required": ["amount", "rate_pct"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

REPORT_TOTALS = {
    "name": "report_totals",
    "description": "Sum a list of rows by column, with optional grouping. Returns ready numbers.",
    "parameters": {
        "type": "object",
        "properties": {
            "rows": {"type": "array", "items": {"type": "object"}},
            "value_field": {"type": "string"},
            "group_field": {"type": "string"},
        },
        "required": ["rows", "value_field"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

# --- Group 4: outside world ---

WEB_SEARCH = {
    "name": "web_search",
    "description": "Search the web and return titles + snippets.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "minLength": 1},
            "max_results": {"type": "integer", "minimum": 1, "maximum": 10, "default": 5},
        },
        "required": ["query"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

WEATHER = {
    "name": "weather",
    "description": "Current weather for a city.",
    "parameters": {
        "type": "object",
        "properties": {
            "city": {"type": "string"},
            "country": {"type": "string", "description": "ISO 3166 alpha-2, e.g. IN"},
        },
        "required": ["city"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

PRICE_LOOKUP = {
    "name": "price_lookup",
    "description": "Look up stock or crypto price.",
    "parameters": {
        "type": "object",
        "properties": {
            "symbol": {"type": "string"},
            "kind": {"type": "string", "enum": ["stock", "crypto"]},
        },
        "required": ["symbol", "kind"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

TRANSLATE = {
    "name": "translate",
    "description": "Translate text between bn, hi and en.",
    "parameters": {
        "type": "object",
        "properties": {
            "text": {"type": "string", "minLength": 1},
            "source": {"type": "string", "enum": ["bn", "hi", "en", "auto"]},
            "target": {"type": "string", "enum": ["bn", "hi", "en"]},
        },
        "required": ["text", "target"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

OCR_READ = {
    "name": "ocr_read",
    "description": "Read text from an image (bill, receipt, handwritten page) the user has uploaded. Returns text; the user will confirm.",
    "parameters": {
        "type": "object",
        "properties": {
            "s3_key": {"type": "string"},
        },
        "required": ["s3_key"],
        "additionalProperties": False,
    },
    "requires_confirmation": False,
}

# --- Registry ---

ALL_TOOLS: list[dict] = [
    TELEGRAM_SEND,
    GMAIL_SEARCH, GMAIL_SUMMARISE, GMAIL_DRAFT, GMAIL_SEND,
    WHATSAPP_SEND, SMS_SEND,
    SHEETS_READ, SHEETS_SEARCH, SHEETS_APPEND, SHEETS_UPDATE,
    DRIVE_FIND, DRIVE_UPLOAD, DOCS_CREATE,
    NOTION_READ, NOTION_WRITE,
    PDF_MAKE,
    CALENDAR_READ, CALENDAR_CREATE, CALENDAR_FREE_SLOTS,
    RAZORPAY_PAYMENT_LINK, RAZORPAY_STATUS, UPI_LINK, REMINDER_CREATE,
    CALCULATE, GST_COMPUTE, REPORT_TOTALS,
    WEB_SEARCH, WEATHER, PRICE_LOOKUP, TRANSLATE, OCR_READ,
]

BY_NAME: dict[str, dict] = {t["name"]: t for t in ALL_TOOLS}

# Which hand must be enabled for a given tool to be usable.
TOOL_TO_HAND: dict[str, str] = {
    "telegram_send": "telegram",
    "gmail_search": "gmail", "gmail_summarise": "gmail", "gmail_draft": "gmail", "gmail_send": "gmail",
    "whatsapp_send": "whatsapp",
    "sms_send": "sms",
    "sheets_read": "sheets", "sheets_search": "sheets", "sheets_append": "sheets", "sheets_update": "sheets",
    "drive_find": "drive", "drive_upload": "drive",
    "docs_create": "docs",
    "notion_read": "notion", "notion_write": "notion",
    "pdf_make": "pdf",
    "calendar_read": "calendar", "calendar_create": "calendar", "calendar_free_slots": "calendar",
    "razorpay_payment_link": "razorpay", "razorpay_status": "razorpay",
    "upi_link": "upi",
    "reminder_create": "reminders",
    "calculate": "calculator", "gst_compute": "calculator", "report_totals": "calculator",
    "web_search": "web_search",
    "weather": "weather",
    "price_lookup": "prices",
    "translate": "translate",
    "ocr_read": "ocr",
}

DEFAULT_ENABLED_HANDS = [
    "calculator",  # never off — enforces "no arithmetic by the model"
    "ocr",
]


def schemas_for(enabled_hands: set[str] | list[str]) -> list[dict]:
    """Filter ALL_TOOLS down to the ones whose hand is enabled.

    Always includes calculator + gst + reports because the no-arithmetic rule
    depends on them.
    """
    enabled = set(enabled_hands or ())
    enabled.add("calculator")
    result = []
    for tool in ALL_TOOLS:
        hand = TOOL_TO_HAND[tool["name"]]
        if hand in enabled:
            # DeepSeek expects OpenAI-compatible: {type: "function", function: {...}}
            result.append({"type": "function", "function": tool})
    return result


def requires_confirmation(name: str) -> bool:
    t = BY_NAME.get(name)
    return bool(t and t.get("requires_confirmation"))
