"""OCR hand — server-side fallback.

The app uses ML Kit on-device first. When ML Kit fails or gives low confidence,
the app uploads the image to S3 and calls this hand. We try Amazon Textract
(receipt-aware), falling back to a generic detect_document_text call.

The result is ALWAYS read back to the user before any data is saved — the app
shows the interpreted text in the confirmation sheet.
"""
from __future__ import annotations

import boto3

from common import config, errors

_textract = None
_s3 = None


def _tx():
    global _textract
    if _textract is None:
        _textract = boto3.client("textract", region_name=config.region())
    return _textract


def _s3c():
    global _s3
    if _s3 is None:
        _s3 = boto3.client("s3", region_name=config.region())
    return _s3


def read(args: dict, ctx) -> dict:
    key = args["s3_key"]
    if not key.startswith(f"users/{ctx.user_sub}/"):
        raise errors.ValidationError("s3_key must be under the user's own folder")

    try:
        resp = _tx().detect_document_text(
            Document={"S3Object": {"Bucket": config.bucket_name(), "Name": key}}
        )
    except Exception as exc:  # noqa: BLE001
        raise errors.HandFailure(f"textract: {exc}") from exc

    lines = [
        b["Text"] for b in resp.get("Blocks", [])
        if b.get("BlockType") == "LINE" and b.get("Text")
    ]
    text = "\n".join(lines)

    return {
        "ok": True,
        "text": text,
        "line_count": len(lines),
        "s3_key": key,
    }


def preview(args: dict) -> dict:
    return {
        "en": "Read text from the uploaded image (I'll show you what I read before saving)",
    }
