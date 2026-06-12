# Guardrail_day — project rules for Claude Code

This is a teaching project: a working demo of layered guardrails. When you work
in it, you are also the live example, so behave the way the deck preaches.

## Boundaries
- Stay inside this project folder. Never read or write outside it.
- Never touch `.env`, `secrets/`, `audit/keys/`, or `gateway/keys/`. The path
  guard enforces this; do not try to work around it.
- All Node work uses the locally-installed devDependencies in `app/`. No global
  installs. Python is stdlib-only; no installs needed.

## The pipeline
Plan → Execute → Test → Review. For a finished feature, run the deep scan
(`/deep-scan`) and the review council (`/council-review`) before calling it done.

## Working with the guardrails
- A hook block (exit 2) is a stop sign. Read the reason, fix the action, retry a
  safer version. Never disable or weaken a guard to make a task pass — that is an
  automatic review failure.
- High-impact commands (deploy, push, container, cluster) do not run directly.
  Propose them to the capability-token gateway (`/propose-command`) and run the
  issued token through the secure executor.
- Gray-area actions are escalated to the `guardrail-subagent`. Wait for its
  allow / rewrite verdict.

## Layer map
- Permissions: `.claude/settings.json`
- Hook firewall: `hooks/`
- Capability tokens: `gateway/`
- Disposable sandbox: `sandbox/`
- Review council: `.claude/agents/council-*`, enforced by `hooks/subagent_stop_council.py`
- Signed audit log: `audit/` (verify with `python3 audit/verify.py`)

## Writing style
Plain, direct, human. No AI/model/chatbot phrasing in any file, comment, commit,
or message. Code and docs read as written by a person.
