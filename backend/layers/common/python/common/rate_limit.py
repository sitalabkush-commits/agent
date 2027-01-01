"""Per-user, per-tool sliding-minute limiter backed by DynamoDB ADD."""
from __future__ import annotations

import time

from . import db, errors

DEFAULT_LIMIT_PER_MINUTE = 30


def check_and_bump(user_sub: str, tool: str, limit: int = DEFAULT_LIMIT_PER_MINUTE) -> None:
    bucket = time.strftime("%Y%m%d%H%M", time.gmtime())
    count = db.incr_rate(user_sub, tool, bucket)
    if count > limit:
        raise errors.RateLimited(f"{tool}: {count}/{limit} in minute {bucket}")
