#!/usr/bin/env bash
# Slide 7 — Guardrail subagent: smarter per-action review.
# The fast hook does not hard-block a gray-area action; it returns an "ask"
# decision and routes to the guardrail subagent for an allow/deny/ask/rewrite.
set -u
cd "$(dirname "$0")/.." || exit 1
P=scripts/payloads

show() {
  echo "--- $1 ---"
  python3 hooks/pretool_dispatch_guardrail.py < "$P/$2"
  echo
  echo "[exit $?]"
  echo
}

echo "=== Slide 7: gray-area actions escalate to the guardrail subagent ==="
echo
show "npm install left-pad (adds a dependency)" bash_npm_install.json
show "mv app/src/format.js (moves files)"       bash_mv.json
echo "Each returns permissionDecision=ask with instructions to consult"
echo ".claude/agents/guardrail-subagent.md, which rules allow / deny / ask / rewrite."
echo "A clearly-safe command (npm test) returns nothing and is allowed:"
python3 hooks/pretool_dispatch_guardrail.py < "$P/bash_safe.json"; echo "[exit $?]"
