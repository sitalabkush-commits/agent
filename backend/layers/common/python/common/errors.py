"""Typed errors that map to friendly English user-facing messages."""
from __future__ import annotations

LOCALES = ("en",)


class AppError(Exception):
    """Base error. Carries a machine code and a message per locale."""

    code = "internal_error"
    http_status = 500
    messages = {
        "en": "Something went wrong. Please try again.",
    }
    next_step = {
        "en": "",
    }

    def __init__(self, detail: str | None = None):
        super().__init__(detail or self.code)
        self.detail = detail

    def to_payload(self, locale: str = "en") -> dict:
        locale = locale if locale in LOCALES else "en"
        return {
            "error": self.code,
            "message": self.messages.get(locale, self.messages["en"]),
            "next_step": self.next_step.get(locale, ""),
            "detail": self.detail,
        }


class NotFound(AppError):
    code = "not_found"
    http_status = 404
    messages = {
        "en": "I couldn't find that.",
    }
    next_step = {
        "en": "Check the name or date and try again.",
    }


class ValidationError(AppError):
    code = "validation_error"
    http_status = 400
    messages = {
        "en": "That input doesn't look right.",
    }
    next_step = {
        "en": "Please check the details and try again.",
    }


class HandNotConnected(AppError):
    code = "hand_not_connected"
    http_status = 412
    messages = {
        "en": "That hand isn't connected yet.",
    }
    next_step = {
        "en": "Open Hands and connect it, then try again.",
    }


class HandDisabled(AppError):
    code = "hand_disabled"
    http_status = 412
    messages = {
        "en": "That hand is switched off in your settings.",
    }
    next_step = {
        "en": "Open Hands and switch it on.",
    }


class ConfirmationRequired(AppError):
    code = "confirmation_required"
    http_status = 202
    messages = {
        "en": "Please confirm before I do that.",
    }
    next_step = {
        "en": "Tap Yes or No in the confirmation sheet.",
    }


class RateLimited(AppError):
    code = "rate_limited"
    http_status = 429
    messages = {
        "en": "Too many actions in a short time.",
    }
    next_step = {
        "en": "Wait a minute and try again.",
    }


class SpendLimitReached(AppError):
    code = "limit_reached"
    http_status = 402
    messages = {
        "en": "You've reached your monthly spending limit.",
    }
    next_step = {
        "en": "Raise the limit in Settings → Limits, or wait for next month.",
    }


class TrialExpired(AppError):
    code = "trial_expired"
    http_status = 402
    messages = {
        "en": "Your 7-day free trial has ended.",
    }
    next_step = {
        "en": "Subscribe from Settings → Plan to keep going.",
    }


class HandFailure(AppError):
    """A hand failed downstream (third-party API, network, etc.)."""

    code = "hand_failure"
    http_status = 502
    messages = {
        "en": "That tool didn't work just now.",
    }
    next_step = {
        "en": "I've logged it. Try again in a moment.",
    }


def to_error(exc: Exception, locale: str = "en") -> tuple[int, dict]:
    """Map any exception to (http_status, payload)."""
    if isinstance(exc, AppError):
        return exc.http_status, exc.to_payload(locale)
    return 500, AppError(detail=str(exc)).to_payload(locale)
