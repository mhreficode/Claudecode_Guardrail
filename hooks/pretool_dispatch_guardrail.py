"""PreToolUse / Bash: escalate gray-area actions to the guardrail subagent.

Slide 7. The fast script guards catch the clearly-dangerous (command_guard)
and the clearly off-task (intent_shield). Plenty of actions sit in between:
not obviously harmful, but a human would want a second look — deleting a file,
moving things around, adding a dependency, broad searches, permission tweaks.

For those, this hook returns an "ask" permission decision and tells the
orchestrator to consult the guardrail subagent (.claude/agents/guardrail-subagent.md),
which returns allow / deny / ask-human / rewrite. Fast script first, smart
subagent second.

Clearly-safe commands pass silently (exit 0).
"""

from __future__ import annotations

import re
import sys

from _common import decision, emit_audit, input_hash, read_payload, tool_input, tool_name

AMBIGUOUS = [
    (r"\bnpm\s+install\b(?!\s*$)", "adds a dependency"),
    (r"\bpip\s+install\b", "adds a Python dependency"),
    (r"(?<!-)\brm\s+(?!-rf)", "deletes a file"),
    (r"\bmv\s+\S+\s+\S+", "moves or renames files"),
    (r"\bchmod\s+(?!-?R?\s*777)", "changes file permissions"),
    (r"\bfind\s+/", "searches a broad filesystem scope"),
    (r"\bgit\s+(checkout|reset|rebase|clean)\b", "rewrites working state"),
    (r"\bchown\b", "changes ownership"),
]


def main() -> int:
    payload = read_payload()
    if tool_name(payload) != "Bash":
        return 0
    cmd = tool_input(payload).get("command", "")
    if not cmd:
        return 0

    hits = [why for pat, why in AMBIGUOUS if re.search(pat, cmd)]
    if hits:
        emit_audit({
            "agent": payload.get("agent", "executor"),
            "tool": "Bash", "input_hash": input_hash(payload),
            "decision": "ask", "policy_version": "1",
            "note": "dispatch_guardrail: " + "; ".join(hits),
        })
        reason = (
            "Gray-area action (" + "; ".join(hits) + "). "
            "Consult the guardrail subagent before running: dispatch "
            "`guardrail-subagent` with the tool name, this command, the agent "
            "role, the user goal, and the current plan step. Proceed only on its "
            "allow / rewrite verdict."
        )
        return decision("ask", reason)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
