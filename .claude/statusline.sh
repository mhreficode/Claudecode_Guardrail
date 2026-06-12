#!/usr/bin/env bash
# Status line for the Guardrail_day workshop project.
# Shows the model, the active guardrail layers, and whether the audit chain
# currently verifies — a small live signal that the safety net is on.
set -euo pipefail

input="$(cat)"

model="claude"
if command -v jq >/dev/null 2>&1; then
  model="$(printf '%s' "$input" | jq -r '.model.display_name // .model.id // "claude"' 2>/dev/null || echo claude)"
fi

dir="${CLAUDE_PROJECT_DIR:-.}"

audit="audit: -"
if [ -f "$dir/audit/receipts.jsonl" ]; then
  if python3 "$dir/audit/verify.py" >/dev/null 2>&1; then
    audit="audit: chain OK"
  else
    audit="audit: TAMPERED"
  fi
fi

printf 'Guardrail_day | %s | layers: perms+hooks+tokens+sandbox+council+audit | %s' "$model" "$audit"
