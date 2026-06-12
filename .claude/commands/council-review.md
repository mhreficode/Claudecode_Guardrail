---
description: Run the five-seat review council on the current change set and record verdicts the Stop hook enforces.
---

Run the review council on the current change set before this work is allowed
to complete.

1. Build the change summary: run `git diff` and `git status` for the project
   and write a two-line summary of what changed and why.
2. Dispatch all five council seats, each with the same diff and summary, each
   read-only:
   - `council-security` (critical)
   - `council-qa` (critical)
   - `council-architecture`
   - `council-devops`
   - `council-product` (critical)
3. Collect each seat's VERDICT (pass / fail / needs-human).
4. Write the combined result to `.council/results.json` in this exact shape:
   ```json
   {
     "session": "<short id>",
     "critical": ["security", "qa", "product"],
     "verdicts": {
       "security": "pass|fail|needs-human",
       "qa": "pass|fail|needs-human",
       "architecture": "pass|fail|needs-human",
       "devops": "pass|fail|needs-human",
       "product": "pass|fail|needs-human"
     }
   }
   ```
5. Present the five verdicts in a short table.

When you try to finish, the `Stop` hook reads `.council/results.json`. If any
critical seat is not `pass`, completion is blocked until the findings are
addressed and the council is re-run. No single seat — and no single agent —
gets final authority over a risky change.
