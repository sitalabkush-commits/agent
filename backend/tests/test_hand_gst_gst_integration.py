"""Integration: calculator + GST + reports as a chain — no arithmetic by the model."""
import json

from hands import calculator, gst, reports


def test_bill_chain_no_model_arithmetic():
    """Simulate what the agent does for 'make a bill for Rahim with 2 items and 18% GST'."""
    # Step 1: the model calls calculator for line totals
    line1 = calculator.calculate("2 * 60")
    line2 = calculator.calculate("1 * 80")
    assert line1["value"] == "120.00"
    assert line2["value"] == "80.00"

    # Step 2: the model calls reports to total
    total = reports.totals(
        [{"amount": line1["value"]}, {"amount": line2["value"]}],
        "amount",
    )
    assert total["total"] == "200.00"

    # Step 3: the model calls gst for tax
    tax = gst.compute_gst(total["total"], 18)
    assert tax["tax"] == "36.00"
    assert tax["total"] == "236.00"
    assert tax["cgst"] == "18.00"
    assert tax["sgst"] == "18.00"

    # The model never does any of this in its own head — every number
    # came from a tool.
