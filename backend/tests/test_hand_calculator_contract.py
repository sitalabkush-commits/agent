"""Contract tests — every hand module imports cleanly and has the expected shape.

This catches typos in `_TOOL_IMPL` and missing functions when hands are added,
without needing live credentials.
"""
import importlib

import pytest

import tool_router


HAND_MODULES = [
    "hands.calculator",
    "hands.gst",
    "hands.reports",
    "hands.telegram_hand",
    "hands.gmail_hand",
    "hands.whatsapp_hand",
    "hands.sms_hand",
    "hands.sheets_hand",
    "hands.drive_hand",
    "hands.docs_hand",
    "hands.notion_hand",
    "hands.pdf_hand",
    "hands.calendar_hand",
    "hands.razorpay_hand",
    "hands.upi_hand",
    "hands.reminder_hand",
    "hands.web_search_hand",
    "hands.weather_hand",
    "hands.price_hand",
    "hands.translate_hand",
    "hands.ocr_hand",
]


@pytest.mark.parametrize("module_path", HAND_MODULES)
def test_hand_module_imports(module_path):
    mod = importlib.import_module(module_path)
    assert mod is not None


def test_every_tool_in_router_has_impl():
    """Every tool in schemas.ALL_TOOLS must map to an importable callable."""
    from common import schemas
    missing = []
    for tool in schemas.ALL_TOOLS:
        name = tool["name"]
        mapping = tool_router._TOOL_IMPL.get(name)
        if not mapping:
            missing.append(name)
            continue
        module_path, fn_name = mapping
        try:
            mod = importlib.import_module(module_path)
            fn = getattr(mod, fn_name, None)
            if not callable(fn):
                missing.append(f"{name} (not callable)")
        except Exception as exc:  # noqa: BLE001
            missing.append(f"{name} ({exc})")
    assert missing == [], f"Missing implementations: {missing}"


def test_every_confirmation_tool_has_preview():
    """Every tool marked requires_confirmation must have a preview() in its module."""
    from common import schemas
    for tool in schemas.ALL_TOOLS:
        if not tool.get("requires_confirmation"):
            continue
        name = tool["name"]
        module_path, _ = tool_router._TOOL_IMPL[name]
        mod = importlib.import_module(module_path)
        assert callable(getattr(mod, "preview", None)), \
            f"{name}: confirmation tool must define preview()"


def test_calculator_gst_reports_always_exposed():
    """The no-arithmetic rule depends on these always being available."""
    from common import schemas
    for enabled in [set(), {"gmail"}, {"telegram"}]:
        tool_names = {s["function"]["name"] for s in schemas.schemas_for(enabled)}
        assert "calculate" in tool_names
        assert "gst_compute" in tool_names
        assert "report_totals" in tool_names


def test_disabled_hand_not_exposed():
    from common import schemas
    tool_names = {s["function"]["name"] for s in schemas.schemas_for({"calculator"})}
    assert "gmail_send" not in tool_names
    assert "telegram_send" not in tool_names


def test_confirmation_flag_matches_router():
    """The confirmation flag on schemas must agree with what the router enforces."""
    from common import schemas
    for tool in schemas.ALL_TOOLS:
        if tool.get("requires_confirmation"):
            assert schemas.requires_confirmation(tool["name"]) is True
