import pytest
from common import dates


def test_parse_formats():
    assert dates.parse_date("2025-01-15").isoformat() == "2025-01-15"
    assert dates.parse_date("15/01/2025").isoformat() == "2025-01-15"
    assert dates.parse_date("15-01-2025").isoformat() == "2025-01-15"


def test_parse_invalid():
    with pytest.raises(ValueError):
        dates.parse_date("not a date")


def test_days_between():
    assert dates.days_between("2025-01-20", "2025-01-15") == 5
    assert dates.days_between("2025-01-10", "2025-01-15") == -5


def test_add_days():
    assert dates.add_days("2025-01-31", 1) == "2025-02-01"


def test_is_due_today():
    from datetime import datetime
    today = dates.now_ist().date().isoformat()
    assert dates.is_due_today(today) is True
    assert dates.is_due_today("2000-01-01") is True
    assert dates.is_due_today("2999-01-01") is False


def test_humanize_today():
    today = dates.now_ist().date().isoformat()
    assert dates.humanize(today, "en") == "Today"
