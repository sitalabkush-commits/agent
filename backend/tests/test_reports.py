import pytest
from hands import reports


def test_totals_simple():
    rows = [
        {"name": "A", "amount": 100},
        {"name": "B", "amount": 250},
        {"name": "C", "amount": 50},
    ]
    r = reports.totals(rows, "amount")
    assert r["total"] == "400.00"
    assert r["row_count"] == 3
    assert r["total_formatted"] == "₹400.00"


def test_totals_grouped():
    rows = [
        {"name": "A", "amount": 100, "status": "due"},
        {"name": "B", "amount": 250, "status": "due"},
        {"name": "C", "amount": 50, "status": "paid"},
    ]
    r = reports.totals(rows, "amount", "status")
    assert r["total"] == "400.00"
    groups = {g["key"]: g for g in r["groups"]}
    assert groups["due"]["total"] == "350.00"
    assert groups["due"]["row_count"] == 2
    assert groups["paid"]["total"] == "50.00"


def test_totals_handles_missing_and_strings():
    rows = [
        {"amount": "₹1,000"},
        {"amount": ""},
        {"amount": None},
        {"amount": 50.5},
    ]
    r = reports.totals(rows, "amount")
    assert r["total"] == "1050.50"
    assert r["row_count"] == 4


def test_totals_empty():
    r = reports.totals([], "amount")
    assert r["total"] == "0.00"
    assert r["row_count"] == 0


def test_count_rows():
    assert reports.count_rows([{}, {}, {}])["row_count"] == 3
