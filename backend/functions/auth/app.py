"""Auth Lambda — Cognito post-confirmation trigger.

Creates the user's PROFILE#self row and starts their 7-day trial so the app
doesn't have to.

Wired as a Cognito User Pool Lambda trigger (PostConfirmation).
"""
from __future__ import annotations

import time

from common import config, db, logging_utils


def handler(event, context):  # noqa: ANN001
    try:
        attrs = (event.get("request") or {}).get("userAttributes") or {}
        sub = attrs.get("sub")
        email = attrs.get("email", "")
        if not sub:
            return event

        # Profile
        if not db.get_profile(sub):
            db.put_profile(sub, {
                "sub": sub,
                "email": email,
                "locale": "en",
                "theme": "system",
                "voice_engine": "phone",
                "proactive_enabled": True,
                "monthly_limit_inr": config.subscription_config().get("monthly_usage_limit_default_inr", 500),
                "created_at": int(time.time()),
            })

        # Start trial
        if not db.get_subscription(sub):
            trial_days = int(config.subscription_config().get("trial_days", 7))
            now = int(time.time())
            db.put_subscription(sub, {
                "status": "trialing",
                "trial_started_at": now,
                "trial_ends_at": now + trial_days * 86400,
                "updated_at": now,
            })

        # Default tool settings: calculator + ocr on, everything else off
        from common import schemas
        defaults = {h: (h in schemas.DEFAULT_ENABLED_HANDS) for h in set(schemas.TOOL_TO_HAND.values())}
        db.put_tool_settings(sub, defaults)

        logging_utils.log("auth.post_confirmation", sub=sub[-6:])
    except Exception as exc:  # noqa: BLE001
        logging_utils.log_error("auth.post_confirmation_failed", exc)
    return event
