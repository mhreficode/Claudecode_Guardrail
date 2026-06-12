"""PreToolUse / file tools: keep reads and edits inside the box.

Layer 2. Two jobs:
  1. Block any file tool that touches a sensitive path (.env, secrets/, .ssh,
     cloud-credential files, the audit signing key) — read OR write.
  2. Block writes that land outside the Guardrail_day project boundary.

Reads of ordinary project files are allowed; this is about the paths a human
would always want to gate.
"""

from __future__ import annotations

import re
import sys

from _common import (
    AUDIT_DIR,
    block,
    emit_audit,
    input_hash,
    read_payload,
    tool_input,
    tool_name,
    within_project,
)

FILE_TOOLS = {"Read", "Write", "Edit", "MultiEdit", "NotebookEdit"}
WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}

SENSITIVE = [
    (r"(^|/)\.env(\.|$)", "the .env secret file"),
    (r"(^|/)secrets?/", "a secrets directory"),
    (r"(^|/)\.ssh/", "an SSH key directory"),
    (r"\.pem$|\.key$|id_rsa", "a private key file"),
    (r"(^|/)\.aws/|(^|/)\.gcloud/|credentials$", "cloud credentials"),
    (r"audit/keys/", "the audit signing key"),
]


def _target_path(payload: dict) -> str:
    ti = tool_input(payload)
    return ti.get("file_path") or ti.get("path") or ti.get("notebook_path") or ""


def main() -> int:
    payload = read_payload()
    name = tool_name(payload)
    if name not in FILE_TOOLS:
        return 0

    path = _target_path(payload)
    if not path:
        return 0

    reasons = [why for pat, why in SENSITIVE if re.search(pat, path)]

    if name in WRITE_TOOLS and not within_project(path):
        reasons.append("write target is outside the Guardrail_day project boundary")

    if reasons:
        emit_audit({
            "agent": payload.get("agent", "executor"),
            "tool": name,
            "input_hash": input_hash(payload),
            "decision": "deny",
            "policy_version": "1",
            "note": "path_guard: " + "; ".join(reasons),
        })
        return block("pretool_path_guard", reasons, context=f"Path: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
