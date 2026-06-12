# Architecture — six layers of defence

The point is not one clever control. It is layers: if one is bypassed, the next
still holds. Each layer below maps to real files in this project.

```
            ┌─────────────────────────────────────────────┐
  action →  │ 1 Permissions   allow / ask / deny           │  .claude/settings.json
            ├─────────────────────────────────────────────┤
            │ 2 Hooks         PreToolUse / PostToolUse      │  hooks/*.py
            │                 SubagentStart / Stop          │
            ├─────────────────────────────────────────────┤
            │ 3 Smart guards  intent shield, capability     │  hooks/pretool_intent_shield.py
            │                 tokens, guardrail subagent     │  gateway/, .claude/agents/guardrail-*
            ├─────────────────────────────────────────────┤
            │ 4 Sandbox       disposable container          │  sandbox/
            ├─────────────────────────────────────────────┤
            │ 5 Council       independent reviewers + gate  │  .claude/agents/council-*
            │                                               │  hooks/subagent_stop_council.py
            ├─────────────────────────────────────────────┤
            │ 6 Audit         signed, hash-chained log      │  audit/
            └─────────────────────────────────────────────┘
```

## Layer 1 — Permissions
`.claude/settings.json` → `permissions`. Hard allow/ask/deny rules and
`defaultMode`. The cheapest, fastest control: enforced by Claude Code before any
hook runs. Reads of secrets and the signing keys are denied here.

## Layer 2 — Hooks
The runtime firewall. Because agents act through tools, the safest control point
is before and after every tool call.
- `pretool_command_guard.py` — blocks foot-gun shell commands.
- `pretool_path_guard.py` — keeps reads/writes off sensitive paths and inside
  the project.
- `posttool_diff_check.py` — diffstat after edits, flags touched secret files.
- `posttool_audit.py` — drops a signed receipt for every tool call (feeds layer 6).
- `subagent_start.py` — records subagent dispatch.

## Layer 3 — Smart guardrails
When a fast pattern is not enough:
- `pretool_intent_shield.py` — Task Shield / DeAction: is the action on-task?
- `pretool_dispatch_guardrail.py` + `.claude/agents/guardrail-subagent.md` —
  escalate gray-area actions for an allow/deny/ask/rewrite ruling.
- `pretool_token_gate.py` + `gateway/` — high-impact commands must carry a
  short-lived, single-use capability token issued by the gateway.
- `.claude/agents/guardrail-agent.md` + `/deep-scan` — the deep scan at the end.

## Layer 4 — Sandbox
`sandbox/run_in_sandbox.py` runs agent code in a throwaway Docker container with
no network, a read-only rootfs, dropped capabilities, and resource limits. Only
allowed results are copied back; the container is destroyed.

## Layer 5 — Review council
`.claude/agents/council-*.md` are five independent, read-only reviewers
(security, QA, architecture, devops, product). They cannot edit code. The
`Stop` hook (`subagent_stop_council.py`) blocks completion if any critical seat
(security, QA, product) does not pass. No single agent has final authority.

## Layer 6 — Audit
`audit/` keeps an append-only, hash-chained, HMAC-signed receipt log. Every line
chains onto the previous one and is signed with a local key, so the log is
tamper-evident. `audit/verify.py` walks the chain and reports the first break.

## The cross-cutting idea
The safest agent is not the most restricted one. It is the agent whose power is
**scoped** (permissions, tokens), **inspected** (hooks, subagent, council),
**isolated** (sandbox), **logged** (audit), and **reversible**.
