# Rollout — adopt this in four steps

Do not build everything at once. Each step is useful on its own; later steps
build on earlier ones. The files named here are the working examples in this
project.

## Step 1 — Minimum safe baseline
- Set `defaultMode` to `default` (or `acceptEdits` where you trust the loop).
- Restrict edits to the project folder.
- Deny secrets and dangerous shell patterns.
- Require approval for network, install, deploy, and git push.

In this repo: `.claude/settings.json` (`permissions`).

## Step 2 — Hook firewall
- Add `PreToolUse` checks for Bash and file tools.
- Add `PostToolUse` diff and secret checks.
- Add a `Stop` / `SubagentStop` check on completion.

In this repo: `hooks/pretool_command_guard.py`, `pretool_path_guard.py`,
`posttool_diff_check.py`, `posttool_audit.py`, `subagent_start.py`,
`subagent_stop_council.py`.

## Step 3 — Smart guardrails
- Add a guardrail subagent for ambiguous actions.
- Add intent-alignment checks.
- Add capability tokens for high-impact commands.
- Add sandbox execution for agent-generated code.

In this repo: `hooks/pretool_dispatch_guardrail.py`,
`hooks/pretool_intent_shield.py`, `gateway/`, `sandbox/`,
`.claude/agents/guardrail-subagent.md`, `.claude/agents/guardrail-agent.md`.

## Step 4 — Organisation-grade security
- Use managed settings so policy is set centrally, not per developer.
- Add signed audit logs (upgrade the local key here to KMS / Sigstore).
- Add a review council before deploy.
- Schedule deep guardrail scans on a cadence (weekly / monthly).

In this repo: `audit/` (signed log), `.claude/agents/council-*.md` +
`hooks/subagent_stop_council.py` (council), `/deep-scan` (deep scan).

## The mindset
Treat coding agents like powerful junior engineers with root access waiting to
happen. Trust their creativity, restrict their authority, verify their actions,
isolate their execution, log their decisions, and escalate anything risky to a
human. Autonomy inside strong, well-designed boundaries.
