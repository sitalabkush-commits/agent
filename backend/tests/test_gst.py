import pytest
from hands import gst


def test_gst_exclusive_18():
    r = gst.compute_gst(1000, 18, inclusive=False)
    assert r["base"] == "1000.00"
    assert r["tax"] == "180.00"
    assert r["total"] == "1180.00"
    assert r["cgst"] == "90.00"
    assert r["sgst"] == "90.00"
    assert r["igst"] == "180.00"


def test_gst_inclusive_18():
    r = gst.compute_gst(1180, 18, inclusive=True)
    assert r["base"] == "1000.00"
    assert r["tax"] == "180.00"
    assert r["total"] == "1180.00"


def test_gst_zero_slab():
    r = gst.compute_gst(500, 0)
    assert r["tax"] == "0.00"
    assert r["total"] == "500.00"


def test_gst_5_percent_odd_paise():
    # 12.34 * 5% = 0.617 -> rounds to 0.62; half = 0.31, other = 0.31
    r = gst.compute_gst("12.34", 5)
    assert r["tax"] == "0.62"
    assert r["cgst"] == "0.31"
    assert r["sgst"] == "0.31"


def test_gst_invalid_rate():
    with pytest.raises(ValueError, match="Unsupported GST rate"):
        gst.compute_gst(100, 7)


def test_gst_formatted_outputs():
    r = gst.compute_gst(100000, 18)
    assert "₹1,18,000.00" == r["total_formatted"]
    assert "₹18,000.00" == r["tax_formatted"]
