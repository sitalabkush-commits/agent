"""Envelope encryption for per-user OAuth tokens and sensitive fields.

We derive a per-user data key from KMS and use AES-GCM to encrypt payloads.
The ciphertext format is: b64(kms_ciphertext) + "." + b64(nonce) + "." + b64(ct)
"""
from __future__ import annotations

import base64
import os
from typing import Any

import boto3
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from . import config

_kms = None


def _kms_client():
    global _kms
    if _kms is None:
        _kms = boto3.client("kms", region_name=config.region())
    return _kms


def _generate_data_key() -> tuple[bytes, bytes]:
    """Return (plaintext_key, encrypted_key)."""
    resp = _kms_client().generate_data_key(
        KeyId=config.kms_key_id(),
        KeySpec="AES_256",
    )
    return resp["Plaintext"], resp["CiphertextBlob"]


def _decrypt_data_key(encrypted_key: bytes) -> bytes:
    resp = _kms_client().decrypt(CiphertextBlob=encrypted_key)
    return resp["Plaintext"]


def encrypt_string(plaintext: str) -> str:
    """Encrypt a UTF-8 string. Returns an opaque token safe to store in DynamoDB."""
    key, enc_key = _generate_data_key()
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), None)
    return ".".join(
        base64.b64encode(part).decode("ascii") for part in (enc_key, nonce, ct)
    )


def decrypt_string(token: str) -> str:
    enc_key_b64, nonce_b64, ct_b64 = token.split(".")
    enc_key = base64.b64decode(enc_key_b64)
    nonce = base64.b64decode(nonce_b64)
    ct = base64.b64decode(ct_b64)
    key = _decrypt_data_key(enc_key)
    return AESGCM(key).decrypt(nonce, ct, None).decode("utf-8")


def encrypt_json(obj: Any) -> str:
    import json
    return encrypt_string(json.dumps(obj, ensure_ascii=False))


def decrypt_json(token: str) -> Any:
    import json
    return json.loads(decrypt_string(token))
