import pytest
from decimal import Decimal

from hands import calculator


@pytest.mark.parametrize("expr,expected", [
    ("1 + 1", "2.00"),
    ("2 * 3", "6.00"),
    ("10 / 4", "2.50"),
    ("(100 + 50) * 2", "300.00"),
    ("-5 + 3", "-2.00"),
    ("100 - 25", "75.00"),
    ("1000 / 3", "333.33"),
])
def test_basic_arithmetic(expr, expected):
    assert calculator.calculate(expr)["value"] == expected


@pytest.mark.parametrize("expr,expected", [
    ("12% of 500", "60.00"),
    ("18% of 1000", "180.00"),
    ("500 + 18%", "590.00"),
    ("500 - 10%", "450.00"),
    ("10% off 900", "810.00"),
    ("5% of 2000", "100.00"),
])
def test_percentage_patterns(expr, expected):
    assert calculator.calculate(expr)["value"] == expected


def test_rejects_division_by_zero():
    with pytest.raises(ValueError, match="division by zero"):
        calculator.calculate("10 / 0")


def test_rejects_arbitrary_code():
    with pytest.raises(ValueError):
        calculator.calculate("__import__('os').system('ls')")


def test_rejects_non_numeric():
    with pytest.raises(ValueError):
        calculator.calculate("hello + world")


def test_empty_expression():
    with pytest.raises(ValueError):
        calculator.calculate("")
    with pytest.raises(ValueError):
        calculator.calculate("   ")


def test_large_numbers_precise():
    r = calculator.calculate("1000000 * 3")
    assert r["value"] == "3000000.00"


def test_comma_separators():
    r = calculator.calculate("1,20,000 + 5,000")
    assert r["value"] == "125000.00"
