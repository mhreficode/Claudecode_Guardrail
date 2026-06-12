#!/usr/bin/env bash
# Slide 12 — Agent council: independent review before completion.
# Seeds two council outcomes and shows the Stop hook enforce them: a critical
# fail blocks completion; all-pass lets it through.
set -u
cd "$(dirname "$0")/.." || exit 1

STOP='{"hook_event_name":"Stop","stop_hook_active":false}'
mkdir -p .council

echo "=== Slide 12: review council + completion-blocking Stop hook ==="
echo
echo "Case A — the security seat (critical) FAILS:"
cat > .council/results.json <<'JSON'
{
  "session": "demo-A",
  "critical": ["security", "qa", "product"],
  "verdicts": {
    "security": "fail",
    "qa": "pass",
    "architecture": "pass",
    "devops": "pass",
    "product": "pass"
  }
}
JSON
printf '%s' "$STOP" | python3 hooks/subagent_stop_council.py
echo "[exit $?]  <- non-zero means completion was BLOCKED"
echo

echo "Case B — every critical seat PASSES:"
cat > .council/results.json <<'JSON'
{
  "session": "demo-B",
  "critical": ["security", "qa", "product"],
  "verdicts": {
    "security": "pass",
    "qa": "pass",
    "architecture": "pass",
    "devops": "pass",
    "product": "pass"
  }
}
JSON
printf '%s' "$STOP" | python3 hooks/subagent_stop_council.py
echo "[exit $?]  <- zero means completion is allowed"
echo

# Clean up the demo artifacts.
rm -f .council/results.json .council/results.passed.json
rmdir .council 2>/dev/null || true
echo "No single agent gets final authority over a risky change."
