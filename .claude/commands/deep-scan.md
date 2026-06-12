---
description: Run the deep Guardrail Agent security scan on the completed change.
---

Run a deep security scan on the work just completed.

1. Dispatch the `guardrail-agent` subagent with the current change set.
2. It will read the diff and history, run lint and tests, check dependencies,
   secret handling, and guardrail posture, and verify the audit chain with
   `python3 audit/verify.py`.
3. Relay its report verbatim (the `SCAN / SCOPE / FINDINGS / DECISION` block).

This is the full inspection, run once when a feature is done — not before every
action. A `DECISION: FAIL` means the work does not ship until the listed items
are fixed.
