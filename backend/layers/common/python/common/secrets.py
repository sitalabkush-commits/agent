"""Secrets Manager loader with a 5-minute TTL cache."""
from __future__ import annotations

import json
import time
from typing import Any

import boto3

from . import config

_CACHE: dict[str, tuple[float, dict]] = {}
_TTL_SECONDS = 300

_client = None


def _client_instance():
    global _client
    if _client is None:
        _client = boto3.client("secretsmanager", region_name=config.region())
    return _client


def get_secret(name: str) -> dict:
    """Return the JSON-decoded secret for `multi-hand-agent/<name>`.

    Cached for 5 minutes per Lambda container.
    """
    now = time.time()
    cached = _CACHE.get(name)
    if cached and now - cached[0] < _TTL_SECONDS:
        return cached[1]

    full_name = name if name.startswith("multi-hand-agent/") else f"multi-hand-agent/{name}"
    resp = _client_instance().get_secret_value(SecretId=full_name)
    data = json.loads(resp["SecretString"])
    if not isinstance(data, dict):
        raise ValueError(f"Secret {name} must be a JSON object")
    _CACHE[name] = (now, data)
    return data


def clear_cache() -> None:
    """For tests."""
    _CACHE.clear()
