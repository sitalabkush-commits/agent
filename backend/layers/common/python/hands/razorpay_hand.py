"""Razorpay hand — payment link creation, status, webhook-paid updates."""
from __future__ import annotations

import time
import uuid

import requests

from common import db, errors, secrets


_BASE = "https://api.razorpay.com/v1"


def _auth() -> tuple[str, str]:
    cfg = secrets.get_secret("razorpay")
    return cfg["key_id"], cfg["key_secret"]


def create_payment_link(args: dict, ctx) -> dict:
    key_id, key_secret = _auth()
    amount_paise = int(round(float(args["amount_inr"]) * 100))
    reference_id = args.get("reference_id") or f"mha-{uuid.uuid4().hex[:12]}"

    payload = {
        "amount": amount_paise,
        "currency": "INR",
        "description": args["description"],
        "reference_id": reference_id,
        "notify": {"sms": True, "email": False},
        "reminder_enable": True,
    }
    if args.get("customer_name") or args.get("phone") or args.get("email"):
        payload["customer"] = {}
        if args.get("customer_name"):
            payload["customer"]["name"] = args["customer_name"]
        if args.get("phone"):
            payload["customer"]["contact"] = args["phone"]
        if args.get("email"):
            payload["customer"]["email"] = args["email"]

    r = requests.post(
        f"{_BASE}/payment_links",
        auth=(key_id, key_secret),
        json=payload,
        timeout=20,
    )
    if r.status_code not in (200, 201):
        raise errors.HandFailure(f"razorpay: {r.status_code} {r.text[:200]}")
    data = r.json()

    db.put_global_link("razorpay", reference_id, ctx.user_sub)

    return {
        "ok": True,
        "reference_id": reference_id,
        "short_url": data.get("short_url"),
        "id": data.get("id"),
        "amount_inr": args["amount_inr"],
    }


def status(args: dict, ctx) -> dict:
    key_id, key_secret = _auth()
    ref = args["reference_id"]
    # Find the payment link by reference_id
    r = requests.get(
        f"{_BASE}/payment_links",
        auth=(key_id, key_secret),
        params={"reference_id": ref},
        timeout=20,
    )
    if r.status_code != 200:
        raise errors.HandFailure(f"razorpay status: {r.status_code}")
    items = r.json().get("items", [])
    if not items:
        return {"found": False, "reference_id": ref}
    link = items[0]
    return {
        "found": True,
        "reference_id": ref,
        "status": link.get("status"),
        "amount_paid": int(link.get("amount_paid", 0)) / 100,
        "amount": int(link.get("amount", 0)) / 100,
        "short_url": link.get("short_url"),
    }


def preview(args: dict) -> dict:
    amount = args.get("amount_inr", 0)
    name = args.get("customer_name", "the customer")
    return {
        "en": f"Create a Razorpay payment link for {name}: ₹{amount}",
    }
