"""SubagentStart: record that a subagent was dispatched.

Layer 5/6 lifecycle. Multi-agent workflows pass work between agents; logging
the start of each subagent gives the audit trail a clean record of who was
asked to do what. Never blocks.
"""

from __future__ import annotations

import sys

from _common import emit_audit, read_payload


def main() -> int:
    payload = read_payload()
    emit_audit({
        "agent": payload.get("subagent_type") or payload.get("agent") or "subagent",
        "tool": "SubagentStart",
        "decision": "allow",
        "policy_version": "1",
        "note": "subagent dispatched",
    })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
