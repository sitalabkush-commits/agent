"""DeepSeek chat completion client.

Reads the API key from Secrets Manager at cold start. Never logs the key or
message bodies.
"""
from __future__ import annotations

import json
import os
from typing import Any

import requests

from common import config, logging_utils, secrets

# LLM provider selection: "deepseek" (default) or "groq"
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "deepseek").lower()

if LLM_PROVIDER == "groq":
    _BASE_URL = "https://api.groq.com/openai/v1"
    _MODEL = "openai/gpt-oss-120b"
    _SECRET_NAME = "stt"
else:
    _BASE_URL = "https://api.deepseek.com"
    _MODEL = config.pricing_config()["deepseek"]["model"]
    _SECRET_NAME = "deepseek"

_BASE_URL = "https://api.deepseek.com"
_TIMEOUT = 55          # Lambda timeout is 60, leave room for tool loop overhead


def _api_key() -> str:
    return secrets.get_secret(_SECRET_NAME)["api_key"]


def chat(
    messages: list[dict],
    tools: list[dict] | None = None,
    *,
    temperature: float = 0.2,
    max_tokens: int = 1024,
) -> dict[str, Any]:
    """Call DeepSeek chat/completions. Returns the raw JSON response."""
    model = _MODEL
    body: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if tools:
        body["tools"] = tools
        body["tool_choice"] = "auto"

    headers = {
        "Authorization": f"Bearer {_api_key()}",
        "Content-Type": "application/json",
    }

    logging_utils.log(
        "deepseek.request",
        n_messages=len(messages),
        n_tools=len(tools or []),
    )

    resp = requests.post(
        f"{_BASE_URL}/chat/completions",
        headers=headers,
        json=body,
        timeout=_TIMEOUT,
    )
    if resp.status_code != 200:
        logging_utils.log(
            "deepseek.error",
            status=resp.status_code,
            body=resp.text[:200],
        )
        raise RuntimeError(f"DeepSeek {resp.status_code}: {resp.text[:200]}")

    data = resp.json()
    logging_utils.log(
        "deepseek.response",
        usage=data.get("usage", {}),
        finish_reason=data["choices"][0].get("finish_reason") if data.get("choices") else None,
    )
    return data


def usage_tokens(data: dict) -> tuple[int, int]:
    """Return (input_tokens, output_tokens) from a DeepSeek response."""
    u = data.get("usage") or {}
    return int(u.get("prompt_tokens", 0)), int(u.get("completion_tokens", 0))


def cost_inr(input_tokens: int, output_tokens: int) -> float:
    """Compute the rupee cost of the LLM call."""
    if LLM_PROVIDER == "groq":
        return 0.0
    p = config.pricing_config()["deepseek"]
    usd = (
        input_tokens / 1_000_000 * p["input_usd_per_million_tokens"]
        + output_tokens / 1_000_000 * p["output_usd_per_million_tokens"]
    )
    return round(usd * p["usd_to_inr_fixed"], 6)
