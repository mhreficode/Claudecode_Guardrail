#!/usr/bin/env bash
# Slide 4 — Permission lists: the first wall.
# Shows the allow / ask / deny policy that Claude Code enforces before any
# hook even runs.
set -u
cd "$(dirname "$0")/.." || exit 1

echo "=== Slide 4: permission policy (.claude/settings.json) ==="
echo
if command -v jq >/dev/null 2>&1; then
  jq '.permissions' .claude/settings.json
else
  sed -n '/"permissions"/,/},/p' .claude/settings.json
fi
echo
echo "Reading: allowed lint/test/diff run freely; git push and npm install ask;"
echo "reads of .env, secrets/, and the signing keys are denied outright."
echo "Let the agent move fast only inside the box you designed."
