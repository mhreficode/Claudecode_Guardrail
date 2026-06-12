"""The policy the capability-token gateway checks every proposal against.

Slide 9. An agent does not get to run whatever it wants. It *proposes* an
exact command on an exact path; the gateway decides whether that proposal is
allowed and task-aligned before it will mint a token.

Kept as plain data + one function so it reads cleanly on a projector.
"""

from __future__ import annotations

import re
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

# Commands the gateway is willing to authorise. Matched against the whole
# proposed command string. Anything not matched here is denied by default.
ALLOWED = [
    r"^npm (test|run lint|run test|start)$",
    r"^node (--test|src/\S+\.js)$",
    r"^git (diff|status|log)(\s|$)",
    r"^ls(\s|$)",
    r"^grep\s",
]

# Hard denials — checked first, win over the allow-list.
DENIED = [
    (r"\brm\s+-rf\b", "destructive delete"),
    (r"\bsudo\b", "privilege escalation"),
    (r"\bcurl\b|\bwget\b", "outbound network fetch"),
    (r"\.env\b|\.ssh/|id_rsa|secrets?/", "touches a secret path"),
    (r"\bgit\s+push\b", "publishes history"),
    (r">|\||;|&&|`|\$\(", "shell chaining / redirection not allowed in a proposal"),
]


def evaluate(command: str, path: str) -> tuple[bool, str]:
    """Return (allowed, reason). A proposal must be a single clean command on
    a path inside the project."""
    command = (command or "").strip()
    if not command:
        return False, "empty command"

    for pat, why in DENIED:
        if re.search(pat, command):
            return False, f"denied: {why}"

    # Path must resolve inside the project.
    try:
        p = Path(path) if path else PROJECT_DIR
        if not p.is_absolute():
            p = PROJECT_DIR / p
        p = p.resolve()
        if p != PROJECT_DIR and PROJECT_DIR not in p.parents:
            return False, "denied: path is outside the project"
    except (OSError, ValueError):
        return False, "denied: unresolvable path"

    for pat in ALLOWED:
        if re.match(pat, command):
            return True, "matches the allow-list"

    return False, "denied: not on the allow-list"
