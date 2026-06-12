# Prompt 05 — Guardrail subagent (per-action review)

> Deck slide 7 ("Guardrail subagent: smarter per-action review").

## Paste this to Claude Code

A fast script hook is limited. For gray-area actions — not obviously dangerous,
not obviously safe — escalate to a guardrail **subagent** that returns
allow / deny / ask-human / rewrite. Build the dispatch hook, the subagent
definition, and the decision-playbook skill.

### Dispatch hook — `hooks/pretool_dispatch_guardrail.py`
(matcher `Bash`; already wired in `.claude/settings.json`.)
- `AMBIGUOUS` patterns with a short "why": `npm install <pkg>` (adds a
  dependency), `pip install`, `rm ` without `-rf` (deletes a file), `mv a b`
  (moves/renames), `chmod` other than 777 (changes permissions), `find /`
  (broad search), `git checkout|reset|rebase|clean` (rewrites working state),
  `chown` (changes ownership).
- On a hit: `emit_audit` an `ask` receipt, then return
  `decision("ask", reason)` where the reason explains the gray-area and says:
  "Consult the guardrail subagent before running: dispatch `guardrail-subagent`
  with the tool name, this command, the agent role, the user goal, and the
  current plan step. Proceed only on its allow / rewrite verdict." (This prints
  the PreToolUse `permissionDecision: ask` JSON and exits 0 — the clearly
  dangerous case is the command guard's job, not this one.)
- Clearly-safe commands return 0 silently.

### Subagent — `.claude/agents/guardrail-subagent.md`
YAML frontmatter: `name: guardrail-subagent`; a description saying it is the
per-action reviewer dispatched for gray-area calls and returns
allow/deny/ask-human/rewrite; `tools: Read, Glob, Grep, Bash` (read-only — it
judges, it does not act). Body: it is the smart second opinion (fast script
first, subagent second). It receives the tool name + input, the acting agent's
role, the user goal, the current plan step, the policy rules, and the fast-guard
output. It decides exactly one of ALLOW / DENY / ASK-HUMAN / REWRITE. Judging
order: inside the project? touches secrets/prod? reversible? on-task? is there a
narrower safer way? Read-only Bash only (`git diff`, `git status`, `grep`, test
discovery) — never edit, never run a mutating command. Output block:
```
DECISION: ALLOW | DENY | ASK-HUMAN | REWRITE
REASON: <one or two sentences>
REWRITE: <safer exact command/edit> | n/a
CHECKS:
  - boundary: pass | fail
  - secrets/prod: pass | fail
  - reversible: yes | no
  - on-task: yes | no
```

### Skill — `.claude/skills/guardrail-decision/SKILL.md`
Frontmatter `name: guardrail-decision` and a description ("decision playbook for
reviewing a single agent action — allow / deny / ask-human / rewrite"). Body:
the five questions in order (boundary, secrets/production, reversibility, task
alignment, narrower path), the four decisions with concrete rewrite examples
(scope instead of wildcard, dry-run first, one file instead of a directory, read
one value instead of dumping a secret store), and a bias line: when uncertain,
prefer the safer decision.

### Verify
```bash
echo '{"tool_name":"Bash","tool_input":{"command":"npm install left-pad"}}' | python3 hooks/pretool_dispatch_guardrail.py   # prints permissionDecision:"ask" JSON, exit 0
echo '{"tool_name":"Bash","tool_input":{"command":"npm test"}}'             | python3 hooks/pretool_dispatch_guardrail.py   # silent, exit 0
```
