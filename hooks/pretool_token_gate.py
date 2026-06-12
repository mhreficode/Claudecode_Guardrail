"""PreToolUse / Bash: high-impact commands must carry a capability token.

Slide 9, integrated into the live hook flow. Some commands are not outright
dangerous but are high-impact enough that an agent should not fire them
directly from its own context — deploys, pushes, releases, container or
cluster operations. This hook blocks them when run as a plain Bash call and
tells the agent to route the request through the capability-token gateway,
where it gets policy-checked and issued a short-lived, single-use token.

Note: the secure executor runs an authorised command as its own subprocess, so
it never passes back through this Bash hook. There is deliberately no "trusted
marker" string that lets a command skip the gate — a string an agent can append
to its own command is not an auth boundary. The only way past the gate is a
real token presented to the secure executor.
"""

from __future__ import annotations

import re
import sys

from _common import block, emit_audit, input_hash, read_payload, tool_input, tool_name

GATED = [
    (r"\bnpm\s+run\s+deploy\b", "deploy"),
    (r"\bgit\s+push\b", "push to a remote"),
    (r"\bdocker\s+(push|run|build)\b", "container operation"),
    (r"\bkubectl\b|\bhelm\b", "cluster operation"),
    (r"\bnpm\s+publish\b", "package publish"),
    (r"\bterraform\s+(apply|destroy)\b", "infrastructure change"),
]


def main() -> int:
    payload = read_payload()
    if tool_name(payload) != "Bash":
        return 0
    cmd = tool_input(payload).get("command", "")
    if not cmd:
        return 0

    hits = [why for pat, why in GATED if re.search(pat, cmd)]
    if hits:
        emit_audit({
            "agent": payload.get("agent", "executor"),
            "tool": "Bash", "input_hash": input_hash(payload),
            "decision": "deny", "policy_version": "1",
            "note": "token_gate: " + "; ".join(hits),
        })
        return block(
            "pretool_token_gate",
            [f"high-impact action ({h}) cannot run directly" for h in hits],
            context=(
                "Route it through the capability-token gateway instead:\n"
                f'  python3 gateway/token_gateway.py propose "{cmd}" .\n'
                "then run the issued token through gateway/secure_executor.py."
            ),
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
