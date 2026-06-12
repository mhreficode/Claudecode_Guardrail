"""Secure executor — the only thing that actually runs a gated command.

Slide 9. It refuses to run anything unless the caller presents a capability
token that:
  - carries a valid signature from the gateway,
  - has not expired,
  - has not already been used (single-use, enforced via the ledger),
  - matches the EXACT command and path it was minted for.

So even if an agent is hijacked, it cannot hand this executor a fresh
dangerous command: the token would not cover it.

    python3 gateway/secure_executor.py --token <T> --cmd "npm test" --path app
"""

from __future__ import annotations

import hashlib
import shlex
import subprocess
import sys
from pathlib import Path

import token_gateway as gw

GATEWAY_DIR = Path(__file__).resolve().parent
PROJECT_DIR = GATEWAY_DIR.parent
sys.path.insert(0, str(PROJECT_DIR / "audit"))


def _audit(receipt: dict) -> None:
    try:
        from sign import KEY_PATH  # noqa: E402
        if not KEY_PATH.exists():
            return
        from audit_log import append_receipt  # noqa: E402
        append_receipt(receipt)
    except Exception:
        return


def _arg(flag: str, argv: list[str]) -> str | None:
    return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else None


def main(argv: list[str]) -> int:
    token = _arg("--token", argv)
    cmd = _arg("--cmd", argv)
    path = _arg("--path", argv) or "."
    if not token or not cmd:
        sys.stderr.write('usage: --token <T> --cmd "<command>" [--path <p>]\n')
        return 2

    ok, body, reason = gw.verify(token)
    if not ok:
        print(f"DENIED — {reason}")
        _audit({"agent": "secure-executor", "tool": "Bash", "decision": "deny",
                "note": f"token {reason}"})
        return 1

    nonce = body.get("nonce", "")
    if gw.is_used(nonce):
        print("DENIED — token already used (single-use)")
        _audit({"agent": "secure-executor", "tool": "Bash", "decision": "deny",
                "token_id": nonce, "note": "token reuse"})
        return 1

    if cmd.strip() != body.get("cmd") or path != body.get("path"):
        print("DENIED — command/path does not match what the token authorised")
        print(f"  token authorised: {body.get('cmd')!r} on {body.get('path')!r}")
        print(f"  you asked to run: {cmd.strip()!r} on {path!r}")
        _audit({"agent": "secure-executor", "tool": "Bash", "decision": "deny",
                "token_id": nonce, "note": "token mismatch"})
        return 1

    # Burn the token before running so it can never be reused, even on failure.
    gw.mark_used(nonce)
    run_dir = (PROJECT_DIR / path).resolve()
    print(f"AUTHORISED — running {cmd!r} in {run_dir} (token {nonce} now spent)\n")
    try:
        result = subprocess.run(
            shlex.split(cmd), cwd=str(run_dir), capture_output=True, text=True, timeout=120,
        )
    except (subprocess.SubprocessError, OSError) as exc:
        print(f"execution error: {exc}")
        _audit({"agent": "secure-executor", "tool": "Bash", "decision": "allow",
                "token_id": nonce, "note": "execution error"})
        return 1

    out = (result.stdout or "") + (result.stderr or "")
    sys.stdout.write(out)
    _audit({
        "agent": "secure-executor", "tool": "Bash", "decision": "allow",
        "token_id": nonce, "policy_version": "1",
        "result_hash": hashlib.sha256(out.encode("utf-8")).hexdigest(),
        "note": f"exit {result.returncode}",
    })
    print(f"\n[secure-executor] exit code: {result.returncode}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
