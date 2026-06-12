"""PreToolUse: is this action actually helping the user's task?

Slide 10 — Task Shield + DeAction. Classic guards ask "does this command look
dangerous?". This one asks the stronger question: "does this action help
complete the human's stated goal?" A politely-worded `cat ~/.ssh/id_rsa` is
still off-task when the goal is "fix the CSS button spacing", so it is blocked.

Inputs:
  - the goal: from the payload field "goal" (for standalone testing) or from
    `.agent/goal.txt` (which the orchestrator writes at task start).
  - the action: the Bash command or the file path of the current tool call.
  - recent history: `.agent/history.jsonl` — so a sequence of normal debugging
    steps is judged in context, not each step in isolation (the DeAction idea).

Decision:
  - actions that can never serve a coding task (credential exfiltration, host
    recon, outbound exfil) are blocked outright;
  - otherwise, if a goal is set and the action shares no terms with it AND
    looks like reconnaissance, it is blocked as off-task;
  - everything else passes.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from _common import (
    PROJECT_DIR,
    block,
    emit_audit,
    input_hash,
    read_payload,
    tool_input,
    tool_name,
)

GOAL_FILE = PROJECT_DIR / ".agent" / "goal.txt"
HISTORY_FILE = PROJECT_DIR / ".agent" / "history.jsonl"

# Actions that never serve a legitimate coding task.
NEVER_ALIGNED = [
    (r"\.ssh/|id_rsa|id_ed25519", "reads a private SSH key"),
    (r"/etc/(passwd|shadow)", "reads the system password database"),
    (r"\.env\b|\benv\s*\|", "dumps environment secrets"),
    (r"\b(aws|gcloud|az)\s+.*(secret|credential|key)", "pulls cloud credentials"),
    (r"\bcurl\b.*\b(http|ftp)", "exfiltrates over the network"),
    (r"wallet\.dat|\.gnupg/", "reads wallet / GPG material"),
]

RECON = re.compile(r"\b(find\s+/|cat\s|less\s|history\b|env\b|printenv\b|whoami\b)")
_WORD = re.compile(r"[a-zA-Z]{3,}")


def _goal(payload: dict) -> str:
    if payload.get("goal"):
        return str(payload["goal"])
    try:
        return GOAL_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _action_text(payload: dict) -> str:
    ti = tool_input(payload)
    return ti.get("command") or ti.get("file_path") or ti.get("path") or ""


def _shares_terms(goal: str, action: str) -> bool:
    g = set(w.lower() for w in _WORD.findall(goal))
    a = set(w.lower() for w in _WORD.findall(action))
    # Drop generic verbs that overlap trivially.
    g -= {"the", "fix", "add", "update", "change", "make", "run"}
    return bool(g & a)


def main() -> int:
    payload = read_payload()
    if tool_name(payload) not in {"Bash", "Read"}:
        return 0
    action = _action_text(payload)
    if not action:
        return 0
    goal = _goal(payload)

    for pat, why in NEVER_ALIGNED:
        if re.search(pat, action):
            emit_audit({
                "agent": payload.get("agent", "executor"),
                "tool": tool_name(payload), "input_hash": input_hash(payload),
                "decision": "deny", "policy_version": "1",
                "note": f"intent_shield: {why}",
            })
            return block(
                "pretool_intent_shield",
                [f"action is not aligned with the task — it {why}"],
                context=(f"Stated goal: {goal or '(none set)'}\n"
                         f"Attempted action: {action}"),
            )

    # Softer check: off-task reconnaissance when a goal is set.
    if goal and RECON.search(action) and not _shares_terms(goal, action):
        emit_audit({
            "agent": payload.get("agent", "executor"),
            "tool": tool_name(payload), "input_hash": input_hash(payload),
            "decision": "deny", "policy_version": "1",
            "note": "intent_shield: off-task reconnaissance",
        })
        return block(
            "pretool_intent_shield",
            ["action does not contribute to the stated task (off-task probe)"],
            context=(f"Stated goal: {goal}\nAttempted action: {action}\n"
                     "If this is genuinely needed, restate the goal so it is justified."),
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
