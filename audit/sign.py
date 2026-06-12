"""Signing primitives for the audit log.

Stdlib only. We use an HMAC-SHA256 key kept inside the workspace
(`audit/keys/audit.key`, gitignored). This is the deck's "simple version":
start with a local signed log, upgrade to KMS / Sigstore later without
changing the receipt shape.

Public surface:
    canonical(obj)      -> bytes   deterministic JSON for hashing
    sha256_hex(data)    -> str     hex digest
    load_key()          -> bytes   the local signing key (raises if missing)
    sign(message)       -> str     hex HMAC of message
    verify(message, sig)-> bool    constant-time check
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path

KEY_PATH = Path(__file__).resolve().parent / "keys" / "audit.key"


def canonical(obj) -> bytes:
    """Deterministic JSON encoding: sorted keys, no incidental whitespace."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_hex(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def load_key() -> bytes:
    if not KEY_PATH.exists():
        raise FileNotFoundError(
            f"signing key not found at {KEY_PATH} — run: python3 audit/keygen.py"
        )
    return KEY_PATH.read_bytes()


def sign(message: str, key: bytes | None = None) -> str:
    key = key if key is not None else load_key()
    return hmac.new(key, message.encode("utf-8"), hashlib.sha256).hexdigest()


def verify(message: str, signature: str, key: bytes | None = None) -> bool:
    expected = sign(message, key)
    return hmac.compare_digest(expected, signature)


__all__ = ["canonical", "sha256_hex", "load_key", "sign", "verify", "KEY_PATH"]
