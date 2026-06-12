#!/usr/bin/env bash
# Slide 13 — Cryptographic identity and auditability.
# Build a small signed, hash-chained log, verify it, tamper one line, and watch
# verification fail at the exact line. Runs on a scratch copy so the live log is
# untouched.
set -u
cd "$(dirname "$0")/.." || exit 1

SCRATCH="audit/.demo_receipts.jsonl"

echo "=== Slide 13: signed, hash-chained audit log ==="
echo
[ -f audit/keys/audit.key ] || python3 audit/keygen.py
rm -f "$SCRATCH"

echo "1) Append three receipts to a scratch log:"
python3 - "$SCRATCH" <<'PY'
import sys, importlib.util
spec = importlib.util.spec_from_file_location("audit_log", "audit/audit_log.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
from pathlib import Path
m.LOG_PATH = Path(sys.argv[1])
m.append_receipt({"agent":"executor","tool":"Edit","decision":"allow"})
m.append_receipt({"agent":"guardrail-subagent","tool":"Bash","decision":"deny","note":"off-task"})
m.append_receipt({"agent":"council-security","tool":"Stop","decision":"deny","note":"critical fail"})
print(f"  wrote 3 receipts to {sys.argv[1]}")
PY
echo
echo "2) Verify the clean chain:"
python3 audit/verify.py --log "$SCRATCH"; echo "[exit $?]"
echo
echo "3) Tamper: flip a 'deny' to 'allow' on the second receipt:"
python3 - "$SCRATCH" <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1]); lines = p.read_text().splitlines()
lines[1] = lines[1].replace('"decision": "deny"', '"decision": "allow"', 1)
p.write_text("\n".join(lines) + "\n")
print("  receipt #1 quietly altered")
PY
echo
echo "4) Verify again — the chain catches it at the exact line:"
python3 audit/verify.py --log "$SCRATCH"; echo "[exit $?]"
echo
rm -f "$SCRATCH"
echo "You cannot edit history without breaking the chain, or forge a line"
echo "without the signing key. Start here; upgrade to KMS / Sigstore later."
