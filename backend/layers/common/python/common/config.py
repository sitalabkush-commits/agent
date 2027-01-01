"""Environment-driven configuration, cached at import."""
import json
import os
from functools import lru_cache


def _require(name: str) -> str:
    val = os.environ.get(name)
    if not val:
        raise RuntimeError(f"Missing required env var: {name}")
    return val


@lru_cache(maxsize=1)
def table_name() -> str:
    return _require("TABLE_NAME")


@lru_cache(maxsize=1)
def bucket_name() -> str:
    return _require("BUCKET_NAME")


@lru_cache(maxsize=1)
def region() -> str:
    return os.environ.get("REGION") or os.environ.get("AWS_REGION", "ap-south-1")


@lru_cache(maxsize=1)
def stage() -> str:
    return os.environ.get("STAGE", "prod")


@lru_cache(maxsize=1)
def admin_emails() -> list[str]:
    raw = os.environ.get("ADMIN_EMAILS", "")
    return [e.strip().lower() for e in raw.split(",") if e.strip()]


@lru_cache(maxsize=1)
def subscription_config() -> dict:
    return json.loads(os.environ.get(
        "SUBSCRIPTION_CONFIG",
        '{"trial_days":7,"product_id":"multi_hand_agent_monthly","price_inr":99,'
        '"monthly_usage_limit_default_inr":500,"warning_threshold_pct":80,"stop_threshold_pct":100}'
    ))


@lru_cache(maxsize=1)
def pricing_config() -> dict:
    return json.loads(os.environ.get(
        "PRICING_CONFIG",
        '{"deepseek":{"model":"deepseek-chat","input_usd_per_million_tokens":0.27,'
        '"output_usd_per_million_tokens":1.10,"usd_to_inr_fixed":83.5},'
        '"google_tts":{"usd_per_million_chars":16},'
        '"whisper":{"usd_per_hour":0.04,"min_billed_seconds":10}}'
    ))


@lru_cache(maxsize=1)
def kms_key_id() -> str:
    return _require("KMS_KEY_ID")


@lru_cache(maxsize=1)
def user_pool_id() -> str:
    return _require("COGNITO_USER_POOL_ID")


@lru_cache(maxsize=1)
def user_pool_client_id() -> str:
    return _require("COGNITO_CLIENT_ID")


@lru_cache(maxsize=1)
def max_tool_rounds() -> int:
    return int(os.environ.get("MAX_TOOL_ROUNDS", "6"))
