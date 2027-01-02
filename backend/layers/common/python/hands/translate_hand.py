"""Translate hand — Amazon Translate (bn, hi, en)."""
from __future__ import annotations

import boto3

from common import config, errors

_LANG = {"bn": "bn", "hi": "hi", "en": "en"}

_client = None


def _tr():
    global _client
    if _client is None:
        _client = boto3.client("translate", region_name=config.region())
    return _client


def translate(args: dict, ctx) -> dict:
    text = args["text"]
    target = _LANG.get(args["target"])
    if not target:
        raise errors.ValidationError(f"unsupported target: {args['target']}")
    source = args.get("source", "auto")
    source_code = _LANG.get(source, "auto")

    resp = _tr().translate_text(
        Text=text[:5000],
        SourceLanguageCode=source_code,
        TargetLanguageCode=target,
    )
    return {
        "translated": resp["TranslatedText"],
        "source_lang": resp.get("SourceLanguageCode"),
        "target_lang": target,
    }
