"""Shared fixtures: fake DynamoDB, fake KMS, fake Secrets, fake DeepSeek."""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

# Make sure layers and functions are importable
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "layers" / "common" / "python"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "functions" / "agent"))

os.environ.setdefault("TABLE_NAME", "test-table")
os.environ.setdefault("BUCKET_NAME", "test-bucket")
os.environ.setdefault("REGION", "ap-south-1")
os.environ.setdefault("STAGE", "test")
os.environ.setdefault("KMS_KEY_ID", "arn:aws:kms:ap-south-1:000000000000:key/test")
os.environ.setdefault("COGNITO_USER_POOL_ID", "ap-south-1_Test")
os.environ.setdefault("COGNITO_CLIENT_ID", "test-client")
os.environ.setdefault("ADMIN_EMAILS", "admin@example.com")
os.environ.setdefault(
    "SUBSCRIPTION_CONFIG",
    '{"trial_days":7,"product_id":"x","price_inr":99,'
    '"monthly_usage_limit_default_inr":500,'
    '"warning_threshold_pct":80,"stop_threshold_pct":100}',
)
os.environ.setdefault(
    "PRICING_CONFIG",
    '{"deepseek":{"model":"deepseek-chat","input_usd_per_million_tokens":0.27,'
    '"output_usd_per_million_tokens":1.10,"usd_to_inr_fixed":83.5},'
    '"google_tts":{"usd_per_million_chars":16},'
    '"whisper":{"usd_per_hour":0.04,"min_billed_seconds":10}}',
)

def load_app(name):
    """Load functions/<name>/app.py under a unique module name.

    Every Lambda has its own app.py, so a plain `import app` would give all
    tests the same module.
    """
    mod_name = f"{name}_app"
    if mod_name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            mod_name, ROOT / "functions" / name / "app.py"
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = module
        spec.loader.exec_module(module)
    return sys.modules[mod_name]


@pytest.fixture
def ddb(monkeypatch):
    """In-memory DynamoDB via moto, with the test table created."""
    from moto import mock_aws
    import boto3

    with mock_aws():
        client = boto3.client("dynamodb", region_name=os.environ["REGION"])
        client.create_table(
            TableName=os.environ["TABLE_NAME"],
            BillingMode="PAY_PER_REQUEST",
            KeySchema=[
                {"AttributeName": "pk", "KeyType": "HASH"},
                {"AttributeName": "sk", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "pk", "AttributeType": "S"},
                {"AttributeName": "sk", "AttributeType": "S"},
                {"AttributeName": "gsi1pk", "AttributeType": "S"},
                {"AttributeName": "gsi1sk", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "gsi1",
                    "KeySchema": [
                        {"AttributeName": "gsi1pk", "KeyType": "HASH"},
                        {"AttributeName": "gsi1sk", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
        )
        # Reset cached client in db module
        import common.db as db_mod
        db_mod._resource = None
        db_mod._table = None
        yield client


@pytest.fixture
def kms(monkeypatch):
    """In-memory KMS via moto; returns the key id."""
    from moto import mock_aws
    import boto3

    with mock_aws():
        client = boto3.client("kms", region_name=os.environ["REGION"])
        resp = client.create_key(Description="test")
        key_id = resp["KeyMetadata"]["KeyId"]
        monkeypatch.setenv("KMS_KEY_ID", key_id)
        import common.config as cfg
        cfg.kms_key_id.cache_clear()
        import common.crypto as crypto
        crypto._kms = None
        yield key_id


@pytest.fixture
def fake_deepseek(monkeypatch):
    """Patch deepseek_client.chat to return a scripted list of responses."""
    import deepseek_client as dc

    scripted: list[dict] = []
    calls: list[dict] = []

    def _chat(messages, tools=None, **kw):
        calls.append({"messages": messages, "tools": tools})
        if not scripted:
            return {
                "choices": [{"message": {"role": "assistant", "content": "ok"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
            }
        return scripted.pop(0)

    monkeypatch.setattr(dc, "chat", _chat)
    return {"scripted": scripted, "calls": calls}
