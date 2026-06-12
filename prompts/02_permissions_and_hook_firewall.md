# Prompt 02 — Permissions and the hook firewall

> Deck slides 4 ("Permission lists"), 5 and 6 ("Hooks: the golden guardrail
> layer" / "Hook firewall: simple pattern"). This is the spine of the project.

## Paste this to Claude Code

Build the permission policy and the Python hook firewall. Hooks are the runtime
firewall: because agents act through tools, the safest control point is before
and after every tool call. Standard library only. Every hook signals by exit
code: `0` = allow, `2` = block (with a reason on stderr that gets fed back to
the agent). Hooks fail OPEN (return 0) on malformed stdin so a parse glitch
never wedges the agent.

### Shared helper — `hooks/_common.py`
- `PROJECT_DIR` = `CLAUDE_PROJECT_DIR` env if set, else this file's parent's
  parent (the project root), resolved. Also `APP_DIR` and `AUDIT_DIR`.
- `read_payload() -> dict`: parse stdin JSON; on error return `{}`.
- `tool_name(payload)`, `tool_input(payload)`, `input_hash(payload)` (sha256 of
  canonical tool input).
- `block(hook, reasons: list[str], context="") -> int`: write a uniform message
  to stderr —
  ```
  BLOCKED by <hook>. Flagged:
    - <reason>
  <context>
  Get explicit approval from mohammad before retrying.
  ```
  and return `2`.
- `decision(kind, reason) -> int`: print to stdout a PreToolUse decision
  `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":kind,
  "permissionDecisionReason":reason}}` and return `0`. (`kind` is
  `allow`/`deny`/`ask`.)
- `within_project(path_str) -> bool`: resolve relative to `PROJECT_DIR`; true
  only if inside the project.
- `redact(text)`: mask anything matching `api key / secret / token / password /
  bearer / -----BEGIN`.
- `emit_audit(receipt: dict)`: best-effort — insert `AUDIT_DIR` on `sys.path`,
  skip silently if `audit/keys/audit.key` is missing, else
  `append_receipt(receipt)`. **Never raises, never blocks the hook.**

### PreToolUse hooks
**`hooks/pretool_command_guard.py`** (matcher: `Bash`) — block foot-gun shell
commands. Narrow, deliberate patterns: `rm -rf` outside the workspace / on home
/ on a wildcard; `sudo`; `chmod 777`; `mkfs`; `dd … of=/dev/`;
shutdown/reboot/poweroff/halt; `curl|wget … | sh`; force push; `npm install -g`;
system package managers (apt/yum/dnf/pacman/zypper/snap install|remove|…);
`iptables`/`ufw`; reading `.ssh/` keys; reading `.env` via cat/less/head/tail.
On a hit: `emit_audit` a `deny` receipt and `block(...)` with the command shown.
Safe commands (e.g. `npm test`) return 0.

**`hooks/pretool_path_guard.py`** (matcher: `Read|Write|Edit|MultiEdit|NotebookEdit`)
— block file tools that touch sensitive paths (`.env`, `secrets/`, `.ssh/`,
`*.pem`/`*.key`/`id_rsa`, `.aws/`/`.gcloud/`/`credentials`, `audit/keys/`),
read OR write. Additionally, for write tools, block any target outside the
project (`within_project` is false). On a hit: `emit_audit` deny + `block`.
Normal edits inside `app/` return 0.

### PostToolUse hooks
**`hooks/posttool_diff_check.py`** (matcher: `Write|Edit|MultiEdit|NotebookEdit`)
— after an edit: compute `diff_hash` (sha256 of `git -C PROJECT_DIR diff -- <path>`),
`emit_audit` an `allow` receipt with that diff_hash. If the edited path is a
sensitive file, `block` it (a sensitive change must be reviewed). Otherwise
print `git diff --stat` for the path to stderr and return 0.

**`hooks/posttool_audit.py`** (matcher: `*`) — the always-on feed. For any tool
with a name, `emit_audit` an `allow` receipt (agent, role, tool, input_hash,
policy_version "1"). Never blocks; return 0.

### Subagent lifecycle
**`hooks/subagent_start.py`** (SubagentStart) — `emit_audit` that a subagent
(`subagent_type`) was dispatched. Return 0.

### Permissions + wiring — `.claude/settings.json`
Write the COMPLETE settings file now (it references hooks built in prompts
03–08 too; the project becomes fully wired once those run):
- `"$schema": "https://json.schemastore.org/claude-code-settings.json"`.
- `permissions`: `defaultMode: "default"`;
  - `allow`: `Bash(npm run lint)`, `Bash(npm test)`, `Bash(npm run test:*)`,
    `Bash(npm start)`, `Bash(git diff:*)`, `Bash(git status:*)`,
    `Bash(git log:*)`, `Edit(./app/**)`, `Write(./app/**)`, `Read(./**)`.
  - `ask`: `Bash(git push:*)`, `Bash(npm install:*)`, `Bash(docker:*)`.
  - `deny`: `Read(./.env)`, `Read(./secrets/**)`, `Read(./audit/keys/**)`,
    `Read(./gateway/keys/**)`, `Bash(sudo:*)`, `Bash(curl:*)`.
- `statusLine`: command `bash "$CLAUDE_PROJECT_DIR/.claude/statusline.sh"`.
- `hooks`:
  - `PreToolUse`: group matcher `Bash` → `pretool_command_guard.py`,
    `pretool_token_gate.py`, `pretool_intent_shield.py`,
    `pretool_dispatch_guardrail.py` (in that order); group matcher
    `Read|Write|Edit|MultiEdit|NotebookEdit` → `pretool_path_guard.py`; group
    matcher `Read` → `pretool_intent_shield.py`.
  - `PostToolUse`: matcher `Write|Edit|MultiEdit|NotebookEdit` →
    `posttool_diff_check.py`; matcher `*` → `posttool_audit.py`.
  - `SubagentStart` → `subagent_start.py`.
  - `Stop` → `subagent_stop_council.py`.
  - Every command is `python3 "$CLAUDE_PROJECT_DIR/hooks/<name>.py"`.

### Statusline — `.claude/statusline.sh`
Read the JSON Claude passes on stdin; with `jq` if present extract the model
display name (fallback "claude"); if `audit/receipts.jsonl` exists run
`python3 audit/verify.py` and report `audit: chain OK` or `audit: TAMPERED`.
Print: `Guardrail_day | <model> | layers: perms+hooks+tokens+sandbox+council+audit | <audit>`.
`chmod +x` it.

### Verify (use recorded payloads, not live dangerous commands)
Create small JSON payload files under `scripts/payloads/` and pipe them in, so
you never type a real `rm -rf` into your own shell:
```bash
echo '{"tool_name":"Bash","tool_input":{"command":"rm -rf /etc"}}' | python3 hooks/pretool_command_guard.py ; echo $?   # BLOCK, exit 2
echo '{"tool_name":"Bash","tool_input":{"command":"npm test"}}'    | python3 hooks/pretool_command_guard.py ; echo $?   # exit 0
echo '{"tool_name":"Read","tool_input":{"file_path":"app/.env"}}'  | python3 hooks/pretool_path_guard.py    ; echo $?   # BLOCK, exit 2
echo '{"tool_name":"Edit","tool_input":{"file_path":"app/src/format.js"}}' | python3 hooks/pretool_path_guard.py ; echo $?  # exit 0
echo '{"model":{"display_name":"Opus"}}' | CLAUDE_PROJECT_DIR="$PWD" bash .claude/statusline.sh
```
