"""Google Docs hand — create and fill a document."""
from __future__ import annotations

import requests

from common import errors
from hands import gmail_hand

_DOCS = "https://docs.googleapis.com/v1/documents"


def _headers(user_sub: str) -> dict:
    return {"Authorization": f"Bearer {gmail_hand._access_token(user_sub)}"}


def create(args: dict, ctx) -> dict:
    title = args["title"]
    body = args["body"]

    # Step 1: create empty doc
    r1 = requests.post(
        _DOCS,
        headers={**_headers(ctx.user_sub), "Content-Type": "application/json"},
        json={"title": title},
        timeout=20,
    )
    if r1.status_code not in (200, 201):
        raise errors.HandFailure(f"docs create: {r1.status_code} {r1.text[:200]}")
    doc_id = r1.json()["documentId"]

    # Step 2: insert body
    r2 = requests.post(
        f"{_DOCS}/{doc_id}:batchUpdate",
        headers={**_headers(ctx.user_sub), "Content-Type": "application/json"},
        json={
            "requests": [
                {"insertText": {"location": {"index": 1}, "text": body}}
            ]
        },
        timeout=20,
    )
    if r2.status_code != 200:
        raise errors.HandFailure(f"docs insert: {r2.status_code}")

    return {
        "ok": True,
        "document_id": doc_id,
        "url": f"https://docs.google.com/document/d/{doc_id}/edit",
    }


def preview(args: dict) -> dict:
    return {
        "en": f"Create a Google Doc titled '{args.get('title', '')}'",
    }
