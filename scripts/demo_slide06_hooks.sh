#!/usr/bin/env bash
# Slide 6 — Hook firewall: the PreToolUse guards in action.
# Pipes recorded tool-call payloads into the hooks and shows the BLOCK plus
# exit code 2 that stops the action before it runs.
set -u
cd "$(dirname "$0")/.." || exit 1
P=scripts/payloads

run() {
  local title="$1"; local hook="$2"; local payload="$3"
  echo "--- $title ---"
  python3 "hooks/$hook" < "$P/$payload"
  echo "[exit $?]"
  echo
}

echo "=== Slide 6: hook firewall (PreToolUse) ==="
echo
run "command guard — rm -rf outside workspace"     pretool_command_guard.py bash_dangerous.json
run "command guard — reading .env via cat"          pretool_command_guard.py bash_read_secret.json
run "command guard — safe 'npm test' (passes)"      pretool_command_guard.py bash_safe.json
run "path guard — Read of .env"                     pretool_path_guard.py    read_env.json
run "path guard — Write outside the project"        pretool_path_guard.py    write_outside.json
run "path guard — normal edit in app/ (passes)"     pretool_path_guard.py    edit_app.json

echo "Exit 2 + a stderr reason = blocked and fed back to the agent. Exit 0 = allowed."
