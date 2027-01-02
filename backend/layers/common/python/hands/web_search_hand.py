"""Web search hand — Brave Search API (fallback: DuckDuckGo HTML)."""
from __future__ import annotations

import requests

from common import errors, secrets


def search(args: dict, ctx) -> dict:
    query = args["query"]
    max_results = min(int(args.get("max_results", 5)), 10)

    try:
        key = secrets.get_secret("websearch")["api_key"]
    except Exception:
        key = None

    if key:
        r = requests.get(
            "https://api.search.brave.com/res/v1/web/search",
            headers={"X-Subscription-Token": key, "Accept": "application/json"},
            params={"q": query, "count": max_results},
            timeout=15,
        )
        if r.status_code != 200:
            raise errors.HandFailure(f"web search: {r.status_code} {r.text[:200]}")
        items = [
            {"title": x.get("title"), "url": x.get("url"), "snippet": x.get("description", "")[:300]}
            for x in r.json().get("web", {}).get("results", [])[:max_results]
        ]
        return {"query": query, "results": items, "count": len(items)}

    # Fallback: DuckDuckGo Instant Answer (no key)
    r = requests.get(
        "https://api.duckduckgo.com/",
        params={"q": query, "format": "json", "no_html": 1},
        timeout=15,
    )
    data = r.json()
    items = []
    if data.get("AbstractText"):
        items.append({"title": data.get("Heading", query), "url": data.get("AbstractURL", ""), "snippet": data["AbstractText"][:300]})
    for topic in data.get("RelatedTopics", [])[:max_results - 1]:
        if isinstance(topic, dict) and topic.get("Text"):
            items.append({"title": topic.get("Text", "")[:60], "url": topic.get("FirstURL", ""), "snippet": topic.get("Text", "")[:300]})

    return {"query": query, "results": items, "count": len(items)}
