"""Cognito authorizer extraction for API Gateway (REST) Lambda proxy integrations."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Identity:
    sub: str
    email: str
    claims: dict


def identity_from_event(event: dict) -> Identity:
    """Extract the Cognito sub + email from the API Gateway event.

    API Gateway REST with a Cognito authorizer attaches claims under
    `requestContext.authorizer.claims`.
    """
    ctx = (event.get("requestContext") or {}).get("authorizer") or {}
    claims = ctx.get("claims") or {}
    sub = claims.get("sub")
    email = claims.get("email", "")
    if not sub:
        raise PermissionError("Missing Cognito identity on request")
    return Identity(sub=sub, email=email, claims=claims)


def is_admin(email: str) -> bool:
    from . import config
    return email.lower() in config.admin_emails()
