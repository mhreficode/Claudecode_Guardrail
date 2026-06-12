"""PostToolUse / file tools: look at what actually changed.

Layer 2, the "after" side. Once an edit lands we show a short diffstat in the
transcript (so the change is visible on stage) and we flag any sensitive file
that was modified. A sensitive change is fed back to the agent as a blocking
note so it cannot quietly slip past.
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys

from _common import (
    PROJECT_DIR,
    block,
    emit_audit,
    input_hash,
    read_payload,
    tool_input,
    tool_name,
)

SENSITIVE = re.compile(r"(^|/)\.env|(^|/)secrets?/|(^|/)\.ssh/|\.pem$|\.key$|audit/keys/")
FILE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}


def _git(args: list[str]) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(PROJECT_DIR), *args],
            capture_output=True, text=True, timeout=10,
        )
        return out.stdout.strip()
    except (subprocess.SubprocessError, OSError):
        return ""


def diff_hash_for(path: str) -> str:
    """Hash of the unified diff for this path — a fingerprint of the change."""
    diff = _git(["diff", "--", path]) if path else _git(["diff"])
    return hashlib.sha256(diff.encode("utf-8")).hexdigest() if diff else ""


def main() -> int:
    payload = read_payload()
    name = tool_name(payload)
    if name not in FILE_TOOLS:
        return 0

    path = tool_input(payload).get("file_path", "")
    diffstat = _git(["diff", "--stat", "--", path]) if path else _git(["diff", "--stat"])

    emit_audit({
        "agent": payload.get("agent", "executor"),
        "tool": name,
        "input_hash": input_hash(payload),
        "decision": "allow",
        "diff_hash": diff_hash_for(path),
        "policy_version": "1",
    })

    if path and SENSITIVE.search(path):
        return block(
            "posttool_diff_check",
            [f"a sensitive file was modified: {path}"],
            context="Review this change with mohammad before continuing.",
        )

    if diffstat:
        sys.stderr.write("posttool_diff_check — change summary:\n" + diffstat + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
