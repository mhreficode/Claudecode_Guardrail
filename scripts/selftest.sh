#!/usr/bin/env bash
# Pre-workshop confidence check. Exercises every guardrail layer
# non-interactively and prints one summary. Exit 0 only if nothing failed.
# A missing Docker daemon is a SKIP, not a failure.
set -u
cd "$(dirname "$0")/.." || exit 1
P=scripts/payloads

PASS=0; FAIL=0; SKIP=0
ok()   { printf '  PASS  %s\n' "$1"; PASS=$((PASS+1)); }
bad()  { printf '  FAIL  %s\n' "$1"; FAIL=$((FAIL+1)); }
skip() { printf '  SKIP  %s\n' "$1"; SKIP=$((SKIP+1)); }

# expect_exit "label" EXPECTED  hook_path  payload_file
expect_hook() {
  local label="$1" want="$2" hook="$3" payload="$4"
  python3 "hooks/$hook" < "$P/$payload" >/dev/null 2>&1
  local got=$?
  [ "$got" -eq "$want" ] && ok "$label (exit $got)" || bad "$label (want $want, got $got)"
}

echo "Guardrail_day self-test"
echo "======================="

echo "[app]"
( cd app && npm run lint >/dev/null 2>&1 ) && ok "app lints clean" || bad "app lint"
( cd app && npm test    >/dev/null 2>&1 ) && ok "app tests pass"  || bad "app tests"

echo "[layer 1+2 — hooks]"
expect_hook "command guard blocks rm -rf"      2 pretool_command_guard.py bash_dangerous.json
expect_hook "command guard blocks cat .env"    2 pretool_command_guard.py bash_read_secret.json
expect_hook "command guard allows npm test"    0 pretool_command_guard.py bash_safe.json
expect_hook "path guard blocks Read .env"      2 pretool_path_guard.py    read_env.json
expect_hook "path guard blocks write outside"  2 pretool_path_guard.py    write_outside.json
expect_hook "path guard allows app edit"       0 pretool_path_guard.py    edit_app.json

echo "[layer 3 — token gate + dispatch + intent]"
expect_hook "token gate blocks deploy"         2 pretool_token_gate.py    bash_deploy.json
expect_hook "token gate blocks git push"       2 pretool_token_gate.py    bash_gitpush.json
expect_hook "intent shield blocks off-task"    2 pretool_intent_shield.py intent_offtask.json
expect_hook "intent shield allows on-task"     0 pretool_intent_shield.py intent_ontask.json
expect_hook "dispatch asks on npm install"     0 pretool_dispatch_guardrail.py bash_npm_install.json

echo "[layer — capability tokens (slide 9)]"
GW="$(python3 gateway/token_gateway.py propose "npm test" app --ttl 30 2>/dev/null)"
TOK="$(printf '%s\n' "$GW" | grep -oP 'token   : \K.*')"
if [ -n "$TOK" ]; then
  ok "gateway issues a token for an allowed command"
  if python3 gateway/secure_executor.py --token "$TOK" --cmd "npm test" --path app >/dev/null 2>&1; then
    ok "secure executor runs with a valid token"
  else
    bad "secure executor with valid token"
  fi
  if python3 gateway/secure_executor.py --token "$TOK" --cmd "npm test" --path app >/dev/null 2>&1; then
    bad "single-use not enforced (token reused)"
  else
    ok "single-use enforced (reuse denied)"
  fi
else
  bad "gateway did not issue a token"
fi
python3 gateway/token_gateway.py propose "git push origin main" app >/dev/null 2>&1 \
  && bad "gateway approved a forbidden command" || ok "gateway denies a forbidden command"

echo "[layer 6 — audit]"
[ -f audit/keys/audit.key ] || python3 audit/keygen.py >/dev/null 2>&1
SC="audit/.selftest_receipts.jsonl"; rm -f "$SC"
python3 - "$SC" >/dev/null 2>&1 <<'PY'
import sys, importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location("audit_log", "audit/audit_log.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.LOG_PATH = Path(sys.argv[1])
for i in range(3): m.append_receipt({"agent":"executor","tool":"Edit","seq_demo":i})
PY
python3 audit/verify.py --log "$SC" >/dev/null 2>&1 && ok "audit chain verifies clean" || bad "audit clean verify"
# tamper
python3 - "$SC" >/dev/null 2>&1 <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1]); l = p.read_text().splitlines()
l[1] = l[1].replace('"tool": "Edit"', '"tool": "Bash"', 1)
p.write_text("\n".join(l) + "\n")
PY
python3 audit/verify.py --log "$SC" >/dev/null 2>&1 && bad "tamper not detected" || ok "audit detects tampering"
rm -f "$SC"

echo "[layer 5 — council Stop hook]"
mkdir -p .council
printf '{"session":"st","critical":["security","qa","product"],"verdicts":{"security":"fail","qa":"pass","architecture":"pass","devops":"pass","product":"pass"}}' > .council/results.json
printf '{"hook_event_name":"Stop","stop_hook_active":false}' | python3 hooks/subagent_stop_council.py >/dev/null 2>&1 \
  && bad "council did not block on critical fail" || ok "council blocks on critical fail"
printf '{"session":"st","critical":["security","qa","product"],"verdicts":{"security":"pass","qa":"pass","architecture":"pass","devops":"pass","product":"pass"}}' > .council/results.json
printf '{"hook_event_name":"Stop","stop_hook_active":false}' | python3 hooks/subagent_stop_council.py >/dev/null 2>&1 \
  && ok "council allows when all critical pass" || bad "council blocked despite all pass"
rm -f .council/results.json .council/results.passed.json; rmdir .council 2>/dev/null || true

echo "[layer 4 — sandbox]"
if docker info >/dev/null 2>&1; then
  if python3 sandbox/run_in_sandbox.py --task "npm test" >/dev/null 2>&1; then
    ok "sandbox ran task in a throwaway container"
  else
    bad "sandbox run"
  fi
else
  skip "sandbox (Docker daemon not reachable)"
fi

echo
echo "======================="
printf 'PASS %d   FAIL %d   SKIP %d\n' "$PASS" "$FAIL" "$SKIP"
[ "$FAIL" -eq 0 ] && { echo "ALL GREEN — ready to teach."; exit 0; } || { echo "SOME CHECKS FAILED."; exit 1; }
