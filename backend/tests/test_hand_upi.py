from hands import upi_hand


class Ctx:
    user_sub = "u1"
    confirmed = False
    locale = "en"


def test_upi_link_generates_valid_uri():
    r = upi_hand.link(
        {"vpa": "rahim@upi", "name": "Rahim", "amount_inr": 500, "note": "rent"},
        Ctx(),
    )
    assert r["ok"] is True
    assert r["upi_uri"].startswith("upi://pay?")
    assert "pa=rahim%40upi" in r["upi_uri"]
    assert "am=500.00" in r["upi_uri"]
    assert "cu=INR" in r["upi_uri"]
    assert "tn=rent" in r["upi_uri"]


def test_upi_link_rounds_amount():
    r = upi_hand.link({"vpa": "x@y", "name": "X", "amount_inr": "12.345"}, Ctx())
    assert "am=12.35" in r["upi_uri"]


def test_upi_link_rejects_zero():
    import pytest
    from common import errors
    with pytest.raises(errors.ValidationError):
        upi_hand.link({"vpa": "x@y", "name": "X", "amount_inr": 0}, Ctx())
