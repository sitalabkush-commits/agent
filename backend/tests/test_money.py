import pytest
from decimal import Decimal
from common import money


@pytest.mark.parametrize("raw,expected", [
    (100, Decimal("100")),
    (100.5, Decimal("100.5")),
    ("500", Decimal("500")),
    ("₹500", Decimal("500")),
    ("1,20,000", Decimal("120000")),
    ("Rs. 250.50", Decimal("250.50")),
    ("INR 100", Decimal("100")),
])
def test_to_decimal(raw, expected):
    assert money.to_decimal(raw) == expected


def test_add_rounds():
    assert money.add("10.005", "0.005") == Decimal("10.01")


def test_percent_of():
    assert money.percent_of("500", "18") == Decimal("90.00")


def test_format_inr_indian_grouping():
    assert money.format_inr(100000) == "₹1,00,000.00"
    assert money.format_inr("1234567.89") == "₹12,34,567.89"
    assert money.format_inr(500) == "₹500.00"
    assert money.format_inr(-250) == "₹-250.00"


def test_rejects_garbage():
    with pytest.raises(Exception):
        money.to_decimal("abc")
