#!/usr/bin/env python3
"""Local smoke test — runs a chat turn against the agent Lambda using a fake
DeepSeek. Useful for quick development checks without deploying.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "layers" / "common" / "python"))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "functions" / "agent"))

os.environ.setdefault("TABLE_NAME", "local-test-table")
os.environ.setdefault("BUCKET_NAME", "local-test-bucket")
os.environ.setdefault("REGION", "ap-south-1")
os.environ.setdefault("STAGE", "dev")
os.environ.setdefault("KMS_KEY_ID", "local-kms")
os.environ.setdefault("COGNITO_USER_POOL_ID", "local")
os.environ.setdefault("COGNITO_CLIENT_ID", "local")
os.environ.setdefault("ADMIN_EMAILS", "")
os.environ.setdefault("SUBSCRIPTION_CONFIG", '{"trial_days":7,"product_id":"x","price_inr":99,"monthly_usage_limit_default_inr":500,"warning_threshold_pct":80,"stop_threshold_pct":100}')
os.environ.setdefault("PRICING_CONFIG", '{"deepseek":{"model":"deepseek-chat","input_usd_per_million_tokens":0.27,"output_usd_per_million_tokens":1.10,"usd_to_inr_fixed":83.5},"google_tts":{"usd_per_million_chars":16},"whisper":{"usd_per_hour":0.04,"min_billed_seconds":10}}')


def main():
    # Mock DeepSeek so we don't need a real key
    import deepseek_client
    deepseek_client.chat = lambda messages, tools=None, **kw: {
        "choices": [{"message": {"role": "assistant", "content": "Local smoke test ok."}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5},
    }

    # Use moto for DynamoDB + KMS
    from moto import mock_aws
    import boto3
    with mock_aws():
        client = boto3.client("dynamodb", region_name="ap-south-1")
        client.create_table(
            TableName="local-test-table",
            BillingMode="PAY_PER_REQUEST",
            KeySchema=[
                {"AttributeName": "pk", "KeyType": "HASH"},
                {"AttributeName": "sk", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "pk", "AttributeType": "S"},
                {"AttributeName": "sk", "AttributeType": "S"},
            ],
        )
        kms = boto3.client("kms", region_name="ap-south-1")
        kms.create_key(Description="local")

        # Reset cached clients
        import common.db as db_mod
        db_mod._resource = None
        db_mod._table = None

        # Seed a user
        db_mod.put_profile("local-user", {"sub": "local-user", "email": "local@test.com"})
        db_mod.put_subscription("local-user", {"status": "active"})

        import app as agent_app
        event = {
            "requestContext": {"authorizer": {"claims": {"sub": "local-user", "email": "local@test.com"}}},
            "body": json.dumps({"message": "hi", "locale": "en"}),
        }
        resp = agent_app.handler(event, None)
        print("Status:", resp["statusCode"])
        print("Body:", resp["body"])


if __name__ == "__main__":
    main()
