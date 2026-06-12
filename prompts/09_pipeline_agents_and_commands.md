# Prompt 09 — Pipeline subagents and the propose command

> Deck slide 2 ("The working assumption": orchestrator, planner, executor,
> reviewer, optional guardrail agent).

## Paste this to Claude Code

Add the standard multi-agent pipeline roles as native subagents, plus the slash
command that routes a high-impact command through the capability-token gateway.

### `.claude/agents/planner.md`
Frontmatter `name: planner`, description ("breaks a task into safe, ordered
steps; names risks, dependencies, and which guardrail layers apply; never edits
or runs commands"), `tools: Read, Glob, Grep`. Body: restate the task in one
sentence; 3–8 concrete ordered steps; per step a risk (low/med/high), a
dependency, and which guardrail layer it touches; flag anything needing a human
decision. Read-only, no fluff. Output block with `TASK / STEPS / RISKS /
NEEDS-HUMAN-INPUT`.

### `.claude/agents/executor.md`
Frontmatter `name: executor`, description ("the only role that mutates files and
runs commands; implements the plan step by step, expecting the hooks to inspect
every action"), `tools: Read, Write, Edit, Glob, Grep, Bash`. Body: implement
the plan one step at a time with small edits; expect the hook firewall to
inspect every call and, if blocked, read the message and adjust — never route
around a guard; high-impact commands go through the token gateway; wait for the
guardrail subagent's verdict on escalated gray-area actions; never weaken a
guard, never invent scope, never write secrets or AI footprint.

### `.claude/agents/reviewer.md`
Frontmatter `name: reviewer`, description ("independent checker; compares result
to the task; verifies correctness, completeness, security, and that guardrails
were not weakened; rejects work that falls short"), `tools: Read, Glob, Grep,
Bash`. Body: re-read the task and plan; read the diff and test results; judge
whether the result matches the task; check correctness/completeness/naming/
structure; treat a weakened or bypassed guard as an automatic reject; confirm
docs updated. Read-only verification, no edits. Output block `VERDICT / REASON /
GAPS / FOLLOW-UPS`.

### `.claude/commands/propose-command.md`
Frontmatter `description` and `argument-hint: "<command>" [path]`. Body: take
`$ARGUMENTS`, run `python3 gateway/token_gateway.py propose $ARGUMENTS`; if
`DENIED`, stop and report why (do not run it another way); if `APPROVED`, run the
issued token through `gateway/secure_executor.py --token <T> --cmd "<command>"
--path <path>` before it expires; report the result and note the token is
single-use and short-lived.

### Verify
Confirm all four files exist with valid YAML frontmatter and that the subagent
`name` values are unique across `.claude/agents/`.
