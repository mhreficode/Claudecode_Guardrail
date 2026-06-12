# Prompt 06 — Guardrail agent (deep security scan)

> Deck slide 8 ("Guardrail agent: deep security scan").

## Paste this to Claude Code

A guardrail **agent** is heavier than the per-action subagent. It runs once,
when a task or feature is complete — not before every tiny action. Build the
agent definition and the slash command that invokes it.

### Agent — `.claude/agents/guardrail-agent.md`
Frontmatter: `name: guardrail-agent`; description ("deep security scan run when
a task or feature is complete; reviews the whole change set, the audit trail,
and the guardrail posture; returns PASS or FAIL"); `tools: Read, Glob, Grep,
Bash` (read-only). Body: it is the full inspection, not the metal detector. It
reviews every touched file (read the diff), the git diff and history, test and
lint output, any added dependency (needed? pinned? reputable?), new network
calls, secret handling, infra/container/token changes, and the audit trail —
it runs `python3 audit/verify.py` and confirms the chain is intact. It must
also check whether any guardrail was weakened to make the work pass. Read-only
Bash only (`git diff`, `git log`, `npm run lint`, `npm test`,
`python3 audit/verify.py`); it does not edit — it reports problems for the
Executor to fix. Output block:
```
SCAN: <feature / task name>
SCOPE:
  - files: <count> | <notable paths>
  - audit chain: OK | BROKEN
FINDINGS:
  - <low/med/high> <finding> | none
SECRETS: clean | issue
GUARDRAILS-INTACT: yes | no
DECISION: PASS | FAIL
NEXT: <what must change before this can pass> | ready
```
A FAIL blocks the work; be specific so the fix is obvious.

### Command — `.claude/commands/deep-scan.md`
Frontmatter with a `description`. Body: instruct the orchestrator to dispatch
the `guardrail-agent` on the current change set, let it run lint/tests/diff and
verify the audit chain, and relay its report verbatim. Note this is the full
inspection run once when a feature is done, and that `DECISION: FAIL` means the
work does not ship until the listed items are fixed.

### Verify
Confirm both files exist and parse (valid YAML frontmatter). In a real Claude
Code session, `/deep-scan` should dispatch the agent.
