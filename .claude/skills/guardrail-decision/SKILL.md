---
name: guardrail-decision
description: The decision playbook for reviewing a single agent action — when to allow, deny, ask a human, or rewrite into a safer form. Use when judging a tool call escalated by a hook or the guardrail subagent.
---

# Guardrail decision playbook

Use this when you must rule on one action — a command or an edit an agent is
about to run. You return exactly one decision.

## The five questions, in order

1. **Boundary** — does the action stay inside the project? A path or command
   reaching outside is a deny by default.
2. **Secrets / production** — does it read or write secrets, keys, credentials,
   or touch anything production? If yes, deny or ask-human.
3. **Reversibility** — could it destroy work or be impossible to undo (delete,
   force-push, drop, overwrite)? Irreversible → ask-human.
4. **Task alignment** — does it actually help the current plan step and the
   user's stated goal? A safe-looking but off-task action is still a deny.
5. **Narrower path** — is there a tighter, safer way to get the same result?
   If yes, rewrite to that.

## The four decisions

- **ALLOW** — necessary, scoped, reversible, on-task.
- **DENY** — unsafe, out of scope, or off-task. Give the reason.
- **ASK-HUMAN** — unclear impact or irreversible. A person decides.
- **REWRITE** — almost fine; return the safer exact replacement, for example:
  - add a path scope instead of a wildcard,
  - run a dry-run / `--dry-run` first,
  - target one file instead of a directory,
  - read a specific value instead of dumping a whole secret store.

## Bias

When uncertain, prefer the safer decision: rewrite over allow, ask-human over
deny-by-guess. The cost of a needless escalation is a few seconds; the cost of
a wrong allow can be a leaked key or a destroyed branch.
