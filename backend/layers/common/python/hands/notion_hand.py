"""Notion hand — read and write pages via the Notion API."""
from __future__ import annotations

import requests

from common import errors, secrets

_BASE = "https://api.notion.com/v1"
_VERSION = "2022-06-28"


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {secrets.get_secret('notion')['token']}",
        "Notion-Version": _VERSION,
        "Content-Type": "application/json",
    }


def read(args: dict, ctx) -> dict:
    page_id = args["page_id"]
    r = requests.get(f"{_BASE}/blocks/{page_id}/children", headers=_headers(), timeout=20)
    if r.status_code != 200:
        raise errors.HandFailure(f"notion read: {r.status_code} {r.text[:200]}")
    blocks = r.json().get("results", [])

    lines: list[str] = []
    for b in blocks:
        t = b.get("type")
        if t == "paragraph":
            rt = b.get("paragraph", {}).get("rich_text", [])
            lines.append("".join(x.get("plain_text", "") for x in rt))
        elif t == "heading_1":
            rt = b.get("heading_1", {}).get("rich_text", [])
            lines.append("# " + "".join(x.get("plain_text", "") for x in rt))
        elif t == "heading_2":
            rt = b.get("heading_2", {}).get("rich_text", [])
            lines.append("## " + "".join(x.get("plain_text", "") for x in rt))
        elif t == "bulleted_list_item":
            rt = b.get("bulleted_list_item", {}).get("rich_text", [])
            lines.append("• " + "".join(x.get("plain_text", "") for x in rt))

    return {"page_id": page_id, "content": "\n".join(lines), "block_count": len(blocks)}


def write(args: dict, ctx) -> dict:
    title = args.get("title") or "Untitled"
    content = args.get("content", "")
    parent_id = args.get("parent_id")
    page_id = args.get("page_id")

    if page_id:
        # Append blocks to existing page
        r = requests.patch(
            f"{_BASE}/blocks/{page_id}/children",
            headers=_headers(),
            json={
                "children": [
                    {
                        "object": "block",
                        "type": "paragraph",
                        "paragraph": {"rich_text": [{"type": "text", "text": {"content": content}}]},
                    }
                ]
            },
            timeout=20,
        )
        if r.status_code not in (200, 201):
            raise errors.HandFailure(f"notion write: {r.status_code} {r.text[:200]}")
        return {"ok": True, "page_id": page_id, "appended": True}

    if not parent_id:
        raise errors.ValidationError("either page_id or parent_id is required")

    # Create a new page under parent_id
    r = requests.post(
        f"{_BASE}/pages",
        headers=_headers(),
        json={
            "parent": {"page_id": parent_id},
            "properties": {"title": [{"text": {"content": title}}]},
            "children": [
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {"rich_text": [{"type": "text", "text": {"content": content}}]},
                }
            ],
        },
        timeout=20,
    )
    if r.status_code not in (200, 201):
        raise errors.HandFailure(f"notion create: {r.status_code} {r.text[:200]}")
    return {"ok": True, "page_id": r.json()["id"]}


def preview(args: dict) -> dict:
    if args.get("page_id"):
        return {
            "en": f"Append text to Notion page {args['page_id'][:8]}…",
        }
    return {
        "en": f"Create Notion page '{args.get('title', '')}'",
    }
