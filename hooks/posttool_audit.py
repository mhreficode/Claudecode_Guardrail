"""PostToolUse / all tools: drop a signed receipt for every action.

Layer 6's always-on feed. A tool that reached PostToolUse already passed the
pre-hooks, so the decision recorded here is "allow". This is the line that lets
you reconstruct, after the fact, exactly which agent ran which tool and when.

Never blocks: append-only, exit 0 no matter what.
"""

from __future__ import annotations

import sys

from _common import emit_audit, input_hash, read_payload, tool_input, tool_name


def main() -> int:
    payload = read_payload()
    name = tool_name(payload)
    if not name:
        return 0

    emit_audit({
        "agent": payload.get("agent", "executor"),
        "role": payload.get("role"),
        "tool": name,
        "input_hash": input_hash(payload),
        "decision": "allow",
        "policy_version": "1",
    })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
