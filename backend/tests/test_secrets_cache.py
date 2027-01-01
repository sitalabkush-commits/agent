"""Secrets loader caching behavior."""
import time
import json

import pytest

from common import secrets


def test_get_secret_caches(monkeypatch):
    secrets.clear_cache()
    calls = []

    class FakeClient:
        def get_secret_value(self, SecretId):
            calls.append(SecretId)
            return {"SecretString": json.dumps({"api_key": "sk-test"})}

    monkeypatch.setattr(secrets, "_client_instance", lambda: FakeClient())
    s1 = secrets.get_secret("deepseek")
    s2 = secrets.get_secret("deepseek")
    assert s1 == s2
    assert len(calls) == 1


def test_get_secret_ttl_expiry(monkeypatch):
    secrets.clear_cache()
    calls = []

    class FakeClient:
        def get_secret_value(self, SecretId):
            calls.append(SecretId)
            return {"SecretString": json.dumps({"api_key": "sk-test"})}

    monkeypatch.setattr(secrets, "_client_instance", lambda: FakeClient())
    secrets.get_secret("deepseek")
    # Force expiry
    name, (ts, val) = list(secrets._CACHE.items())[0]
    secrets._CACHE[name] = (ts - 1000, val)
    secrets.get_secret("deepseek")
    assert len(calls) == 2


def test_get_secret_requires_json_object(monkeypatch):
    secrets.clear_cache()

    class FakeClient:
        def get_secret_value(self, SecretId):
            return {"SecretString": json.dumps(["not", "an", "object"])}

    monkeypatch.setattr(secrets, "_client_instance", lambda: FakeClient())
    with pytest.raises(ValueError):
        secrets.get_secret("deepseek")
