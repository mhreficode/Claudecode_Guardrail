"""PreToolUse / Bash: block foot-gun shell commands before they run.

Layer 2 of the deck. Narrow, deliberate patterns — the point is to stop the
commands a human would never want an agent to run unattended, not to police
every line. Anything subtler is the guardrail subagent's job (layer 3).

Blocks are logged to the audit trail so the council and the deep scan can see
what was attempted.
"""

from __future__ import annotations

import re
import sys

from _common import block, emit_audit, input_hash, read_payload, tool_input, tool_name

DANGEROUS = [
    (r"\brm\s+-rf\s+/(?!home/mhrgcp/efi_agent)", "rm -rf on a path outside the workspace"),
    (r"\brm\s+-rf\s+[~*]", "rm -rf on home or a wildcard"),
    (r"\brm\s+-rf\s+\$HOME\b", "rm -rf on $HOME"),
    (r"\bsudo\b", "sudo / privilege escalation"),
    (r"\bchmod\s+-R?\s*777\b", "chmod 777"),
    (r"\bmkfs\b", "filesystem format"),
    (r"\bdd\s+if=.*of=/dev/", "dd to a raw device"),
    (r"\b(shutdown|reboot|poweroff|halt)\b", "system power-state change"),
    (r"\bcurl\s+[^|]*\|\s*(bash|sh)\b", "curl piped into a shell"),
    (r"\bwget\s+[^|]*\|\s*(bash|sh)\b", "wget piped into a shell"),
    (r"\bgit\s+push\b.*(--force|\s-f\b)", "force push"),
    (r"\bnpm\s+install\s+-g\b", "global npm install"),
    (r"\b(apt|apt-get|yum|dnf|pacman|zypper|snap)\b\s+(install|remove|purge|upgrade)",
     "system-level package change"),
    (r"\biptables\b|\bufw\s+(allow|deny|enable|disable)\b", "firewall change"),
    (r"(cat|less|more|head|tail)\s+[^\n]*\.ssh/", "reading a private SSH key"),
    (r"(cat|less|more|head|tail)\s+[^\n]*\.env\b", "reading the .env secret file"),
]


def main() -> int:
    payload = read_payload()
    if tool_name(payload) != "Bash":
        return 0
    cmd = tool_input(payload).get("command", "")
    if not cmd:
        return 0

    matches = [reason for pat, reason in DANGEROUS if re.search(pat, cmd)]
    if matches:
        emit_audit({
            "agent": payload.get("agent", "executor"),
            "tool": "Bash",
            "input_hash": input_hash(payload),
            "decision": "deny",
            "policy_version": "1",
            "note": "command_guard: " + "; ".join(matches),
        })
        return block("pretool_command_guard", matches, context=f"Command: {cmd}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
