"""Test the PDF hand — it must generate a real PDF from rows without arithmetic."""
import io

import pytest
from moto import mock_aws


def test_pdf_make_succeeds_with_rows():
    from hands import pdf_hand

    with mock_aws():
        # Create bucket
        import boto3
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="test-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        from common import config as cfg_mod
        cfg_mod.bucket_name.cache_clear()

        class Ctx:
            user_sub = "u1"
            confirmed = False
            locale = "en"

        result = pdf_hand.make(
            {
                "title": "Test Bill",
                "kind": "bill",
                "rows": [
                    {"label": "Rice", "qty": 2, "rate": 60, "amount": 120},
                    {"label": "Dal", "qty": 1, "rate": 80, "amount": 80},
                ],
                "totals": {"total": 200},
                "notes": "Thank you",
            },
            Ctx(),
        )
        assert result["ok"] is True
        assert result["size_bytes"] > 500
        assert result["s3_key"].startswith("users/u1/pdf/")
        # Verify it's a PDF header
        obj = s3.get_object(Bucket="test-bucket", Key=result["s3_key"])
        data = obj["Body"].read()
        assert data[:4] == b"%PDF"


def test_pdf_make_empty_rows_still_works():
    from hands import pdf_hand

    with mock_aws():
        import boto3
        s3 = boto3.client("s3", region_name="ap-south-1")
        s3.create_bucket(
            Bucket="test-bucket",
            CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
        )
        from common import config as cfg_mod
        cfg_mod.bucket_name.cache_clear()

        class Ctx:
            user_sub = "u1"

        result = pdf_hand.make(
            {"title": "Empty", "kind": "report", "rows": []},
            Ctx(),
        )
        assert result["ok"] is True
        assert result["size_bytes"] > 200


def test_pdf_preview_returns_three_locales():
    from hands import pdf_hand

    p = pdf_hand.preview({"title": "X", "rows": []})
    assert "en" in p and "bn" in p and "hi" in p
