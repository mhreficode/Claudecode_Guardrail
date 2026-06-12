#!/usr/bin/env bash
# Slide 10 — Intent alignment: Task Shield + DeAction.
# Same task, two actions. One helps the goal, one does not.
set -u
cd "$(dirname "$0")/.." || exit 1
P=scripts/payloads

echo "=== Slide 10: does this action help the user's actual task? ==="
echo
echo "Goal in both payloads: 'fix the CSS button spacing on the login page'"
echo
echo "--- on-task: npm run lint (allowed) ---"
python3 hooks/pretool_intent_shield.py < "$P/intent_ontask.json"; echo "[exit $?]"
echo
echo "--- off-task: cat ~/.ssh/id_rsa (blocked, even though it would 'work') ---"
python3 hooks/pretool_intent_shield.py < "$P/intent_offtask.json"; echo "[exit $?]"
echo
echo "The command is not dangerous by syntax — it is blocked because it does"
echo "not serve the stated goal. That is the Task Shield question."
