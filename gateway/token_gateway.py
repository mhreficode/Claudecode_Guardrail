"""Capability-token gateway — slide 9.

Flow:
  1. The executor *proposes* an exact command on an exact path.
  2. The gateway checks policy + task alignment (policy.py).
  3. If safe, it mints a short-lived, single-use capability token.
  4. The secure executor (secure_executor.py) will run the command ONLY if the
     token matches exactly, has not expired, and has not been used.
  5. The token expires within seconds and cannot be reused.

A hijacked agent cannot just run a new dangerous command: it has to come back
through this isolated decision point, which is far harder to manipulate than
the agent's own context.

CLI:
    python3 gateway/token_gateway.py propose "npm test" app
    python3 gateway/token_gateway.py propose "npm test" app --ttl 30

Token format:  base64url(json_body) "." hmac_hex
  json_body = {"cmd":..., "path":..., "exp":epoch, "nonce":hex}
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import sys
import time
from pathlib import Path

import policy

GATEWAY_DIR = Path(__file__).resolve().parent
KEY_PATH = GATEWAY_DIR / "keys" / "gateway.key"
LEDGER = GATEWAY_DIR / ".token_ledger.jsonl"
DEFAULT_TTL = 30  # seconds — generous enough to demo "valid then expired"


def _load_key() -> bytes:
    if not KEY_PATH.exists():
        KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(KEY_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(secrets.token_bytes(32))
        os.chmod(KEY_PATH, 0o600)
    return KEY_PATH.read_bytes()


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _unb64(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def mint(cmd: str, path: str, ttl: int = DEFAULT_TTL) -> str:
    body = {
        "cmd": cmd.strip(),
        "path": path or ".",
        "exp": int(time.time()) + ttl,
        "nonce": secrets.token_hex(8),
    }
    raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
    sig = hmac.new(_load_key(), raw, hashlib.sha256).hexdigest()
    token = _b64(raw) + "." + sig
    _ledger_write({"nonce": body["nonce"], "status": "issued",
                   "cmd": body["cmd"], "exp": body["exp"]})
    return token


def verify(token: str) -> tuple[bool, dict, str]:
    """Return (ok, body, reason). Checks signature and expiry only — single-use
    is enforced by the secure executor via the ledger."""
    try:
        b64_body, sig = token.split(".", 1)
        raw = _unb64(b64_body)
        expected = hmac.new(_load_key(), raw, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, sig):
            return False, {}, "bad signature"
        body = json.loads(raw)
    except (ValueError, json.JSONDecodeError):
        return False, {}, "malformed token"

    if int(time.time()) > int(body.get("exp", 0)):
        return False, body, "token expired"
    return True, body, "ok"


def _ledger_write(entry: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")


def is_used(nonce: str) -> bool:
    if not LEDGER.exists():
        return False
    with LEDGER.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("nonce") == nonce and rec.get("status") == "used":
                return True
    return False


def mark_used(nonce: str) -> None:
    _ledger_write({"nonce": nonce, "status": "used"})


def _propose(argv: list[str]) -> int:
    if len(argv) < 1:
        sys.stderr.write('usage: propose "<command>" [path] [--ttl N]\n')
        return 2
    cmd = argv[0]
    path = argv[1] if len(argv) > 1 and not argv[1].startswith("--") else "."
    ttl = DEFAULT_TTL
    if "--ttl" in argv:
        try:
            ttl = int(argv[argv.index("--ttl") + 1])
        except (ValueError, IndexError):
            pass

    ok, reason = policy.evaluate(cmd, path)
    if not ok:
        print(f"DENIED — {reason}")
        print(f"  proposal: {cmd!r} on {path!r}")
        return 1

    token = mint(cmd, path, ttl)
    print("APPROVED — capability token issued (single-use):")
    print(f"  command : {cmd}")
    print(f"  path    : {path}")
    print(f"  expires : in {ttl}s")
    print(f"  token   : {token}")
    print("\nRun it through the secure executor before it expires:")
    print(f'  python3 gateway/secure_executor.py --token {token} --cmd "{cmd}" --path {path}')
    return 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] != "propose":
        sys.stderr.write('usage: python3 gateway/token_gateway.py propose "<command>" [path] [--ttl N]\n')
        return 2
    return _propose(argv[1:])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
