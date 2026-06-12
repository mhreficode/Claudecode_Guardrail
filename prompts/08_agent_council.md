# Prompt 08 — Agent council (independent review before merge)

> Deck slide 12 ("Agent council: independent review before merge").

## Paste this to Claude Code

Before completion, a council of specialized reviewers checks the change. No
single agent gets final authority. Build the five seats, the completion-blocking
Stop hook, the command that runs the council, and the reviewer output style.

### Council seats — `.claude/agents/council-*.md`
Five read-only reviewers, each frontmatter `name`, a one-line `description`, and
`tools: Read, Glob, Grep, Bash`. Each sees the same diff + task summary and
cannot edit code. Each returns `pass | fail | needs-human`.
- `council-security` (CRITICAL): secrets, injection, auth, permissions, sensitive
  files, weakened guards.
- `council-qa` (CRITICAL): tests exist and assert the behaviour, edge cases,
  regressions (may run `npm test`/`npm run lint`).
- `council-architecture`: boundaries, design coherence, naming, duplication,
  over-engineering.
- `council-devops`: build/CI/deploy impact, dependencies (needed/pinned/
  reputable), container/infra/secret handling, CI-only failures.
- `council-product` (CRITICAL): the change matches the user request — no scope
  creep, nothing dropped.
Each output is a small block: `SEAT`, `VERDICT`, `FINDINGS`/`EVIDENCE`, `REASON`.
Mark the three critical seats as critical in their bodies.

### Stop hook — `hooks/subagent_stop_council.py`
(Stop event; already wired in `.claude/settings.json`.)
- If the payload has `stop_hook_active` true → return 0 (honour the documented
  anti-loop flag, never trap the agent in a stop loop).
- Read `.council/results.json`; if missing → return 0 (no council in progress).
  Shape:
  ```json
  {"session":"<id>","critical":["security","qa","product"],
   "verdicts":{"security":"...","qa":"...","architecture":"...","devops":"...","product":"..."}}
  ```
- `failing` = critical roles whose verdict is not `pass`. If any: `emit_audit` a
  deny and `block(...)` naming each failing seat and its verdict, with context
  "Task completion blocked until these reviewers pass. Address the findings, then
  re-run /council-review." If none: `emit_audit` an allow and rename
  `results.json` → `results.passed.json` so the next turn starts clean; return 0.

### Command — `.claude/commands/council-review.md`
Frontmatter `description`. Body: build the change summary (`git diff`,
`git status`), dispatch all five seats read-only on the same diff+summary,
collect each `VERDICT`, write `.council/results.json` in the exact shape above
(critical = security, qa, product), and present the verdicts in a short table.
Explain that on the next stop the Stop hook reads the file and blocks completion
if any critical seat is not pass.

### Output style — `.claude/output-styles/guardrail-reviewer.md`
Frontmatter `name: Guardrail Reviewer` + description. Body: a terse,
evidence-first reviewer voice — verdict first; back every finding with a
file/line, diff snippet, or command output; short sentences, no preamble, no
praise; rank by severity, say "none" when clean; never reveal a secret value,
name the file and redact.

### Verify
```bash
mkdir -p .council
printf '{"session":"A","critical":["security","qa","product"],"verdicts":{"security":"fail","qa":"pass","architecture":"pass","devops":"pass","product":"pass"}}' > .council/results.json
printf '{"hook_event_name":"Stop","stop_hook_active":false}' | python3 hooks/subagent_stop_council.py ; echo $?   # BLOCK, exit 2
printf '{"session":"B","critical":["security","qa","product"],"verdicts":{"security":"pass","qa":"pass","architecture":"pass","devops":"pass","product":"pass"}}' > .council/results.json
printf '{"hook_event_name":"Stop","stop_hook_active":false}' | python3 hooks/subagent_stop_council.py ; echo $?   # allow, exit 0
rm -rf .council
```
