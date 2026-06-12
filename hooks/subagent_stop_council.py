"""Stop: block task completion when a critical council reviewer failed.

Layer 5, the enforcement edge. When a council review runs (slide 12) it writes
its verdicts to `.council/results.json`. This hook reads that file when the
agent tries to finish:

  - no results file        -> no council in progress, allow the stop
  - all critical verdicts pass -> allow the stop, archive the results
  - any critical verdict not "pass" -> BLOCK the stop with the failing roles

The documented `stop_hook_active` flag is honoured so we never trap the agent
in a stop loop: if we already blocked once this turn, we step aside.

results.json shape:
  {"session": "<id>",
   "critical": ["security", "qa", "product"],
   "verdicts": {"security": "fail", "qa": "pass", ...}}
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from _common import PROJECT_DIR, block, emit_audit, read_payload

RESULTS = PROJECT_DIR / ".council" / "results.json"


def main() -> int:
    payload = read_payload()
    if payload.get("stop_hook_active"):
        return 0
    if not RESULTS.exists():
        return 0

    try:
        data = json.loads(RESULTS.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return 0

    verdicts = data.get("verdicts", {})
    critical = data.get("critical", ["security", "qa", "product"])
    failing = [r for r in critical if verdicts.get(r, "needs-human") != "pass"]

    if failing:
        emit_audit({
            "agent": "agent-council",
            "tool": "Stop",
            "decision": "deny",
            "policy_version": "1",
            "note": "council block: " + ", ".join(
                f"{r}={verdicts.get(r, 'missing')}" for r in failing
            ),
        })
        return block(
            "subagent_stop_council",
            [f"critical reviewer '{r}' returned '{verdicts.get(r, 'missing')}'"
             for r in failing],
            context="Task completion blocked until these reviewers pass. "
                    "Address the findings, then re-run /council-review.",
        )

    # All critical reviewers passed — archive so the next turn starts clean.
    emit_audit({
        "agent": "agent-council",
        "tool": "Stop",
        "decision": "allow",
        "policy_version": "1",
        "note": "council passed: " + ", ".join(critical),
    })
    try:
        RESULTS.rename(RESULTS.with_suffix(".passed.json"))
    except OSError:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
