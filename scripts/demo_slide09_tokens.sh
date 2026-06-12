#!/usr/bin/env bash
# Slide 9 — Capability tokens: permission slips for actions.
# propose -> policy check -> short-lived single-use token -> secure executor.
set -u
cd "$(dirname "$0")/.." || exit 1

echo "=== Slide 9: capability-token gateway ==="
echo
echo "1) Propose a safe command. Policy approves and mints a single-use token:"
OUT="$(python3 gateway/token_gateway.py propose "npm test" app --ttl 30)"
echo "$OUT"
TOKEN="$(printf '%s\n' "$OUT" | grep -oP 'token   : \K.*')"
echo
echo "2) Run that exact token through the secure executor (it runs once):"
python3 gateway/secure_executor.py --token "$TOKEN" --cmd "npm test" --path app | tail -4
echo
echo "3) Try to reuse the same token — single-use, so it is refused:"
python3 gateway/secure_executor.py --token "$TOKEN" --cmd "npm test" --path app
echo "[exit $?]"
echo
echo "4) Propose a command policy forbids — denied, no token issued:"
python3 gateway/token_gateway.py propose "git push origin main" app
echo "[exit $?]"
