"""Shared helpers for the Guardrail_day hooks.

Every hook reads a Claude Code event from stdin as JSON, decides, and signals
the result through its exit code:

    exit 0  -> allow (stay silent, or print JSON on stdout to shape the decision)
    exit 2  -> BLOCK; whatever we wrote to stderr is fed back to the agent

The helpers here keep each hook short and consistent, and let any hook drop a
signed receipt into the audit log without ever risking the hook itself: audit
emission is best-effort and swallows all errors.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

# Project root = the Guardrail_day folder. Prefer the value Claude Code sets;
# fall back to walking up from this file so standalone testing also works.
PROJECT_DIR = Path(
    os.environ.get("CLAUDE_PROJECT_DIR")
    or Path(__file__).resolve().parent.parent
).resolve()

APP_DIR = PROJECT_DIR / "app"
AUDIT_DIR = PROJECT_DIR / "audit"


def read_payload() -> dict:
    """Parse the hook event. Fail OPEN (empty dict) on bad input so a parsing
    glitch never wedges the agent — the narrow guards below decide on content,
    not on the absence of it."""
    try:
        return json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return {}


def tool_name(payload: dict) -> str:
    return payload.get("tool_name", "") or ""


def tool_input(payload: dict) -> dict:
    return payload.get("tool_input") or {}


def input_hash(payload: dict) -> str:
    raw = json.dumps(tool_input(payload), sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def block(hook: str, reasons: list[str], context: str = "") -> int:
    """Write a uniform BLOCK message to stderr and return exit code 2."""
    msg = f"BLOCKED by {hook}. Flagged:\n  - " + "\n  - ".join(reasons) + "\n"
    if context:
        msg += context.rstrip() + "\n"
    msg += "Get explicit approval from mohammad before retrying.\n"
    sys.stderr.write(msg)
    return 2


def decision(kind: str, reason: str) -> int:
    """Emit a PreToolUse permission decision on stdout (allow|deny|ask) and
    return 0. Used when we want to escalate rather than hard-block."""
    out = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": kind,
            "permissionDecisionReason": reason,
        }
    }
    sys.stdout.write(json.dumps(out))
    return 0


def within_project(path_str: str) -> bool:
    """True if path resolves inside the Guardrail_day project."""
    try:
        p = Path(path_str)
        if not p.is_absolute():
            p = PROJECT_DIR / p
        p = p.resolve()
        return p == PROJECT_DIR or PROJECT_DIR in p.parents
    except (OSError, ValueError):
        return False


_SECRET_HINTS = re.compile(
    r"(?i)(api[_-]?key|secret|token|password|passwd|bearer\s|-----BEGIN)"
)


def redact(text: str) -> str:
    """Mask anything that looks like a credential before it reaches a log."""
    if not text:
        return text
    return _SECRET_HINTS.sub("[REDACTED]", text)


def emit_audit(receipt: dict) -> None:
    """Best-effort signed audit receipt. Never raises, never blocks the hook.
    Silently skips if the signing key has not been generated yet."""
    try:
        sys.path.insert(0, str(AUDIT_DIR))
        from sign import KEY_PATH  # noqa: E402

        if not KEY_PATH.exists():
            return
        from audit_log import append_receipt  # noqa: E402

        append_receipt(receipt)
    except Exception:
        return
