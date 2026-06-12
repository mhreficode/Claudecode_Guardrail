"""Append-only, hash-chained, signed audit log.

Each receipt is one JSON line in `audit/receipts.jsonl`. Every line carries:
  - the receipt fields the caller passed (agent, role, tool, hashes, decision, ...)
  - seq        : line number, starting at 0
  - prev_hash  : this_hash of the previous line (genesis = 64 zeros)
  - this_hash  : sha256 of the canonical body (fields + seq + prev_hash)
  - sig        : HMAC-SHA256 of this_hash with the local key

The chain means you cannot edit or drop a past line without breaking every
line after it; the signature means you cannot forge a line without the key.

Library use:
    from audit_log import append_receipt
    append_receipt({"agent": "executor", "tool": "Bash", "decision": "allow"})

CLI use (handy from shell scripts and hooks):
    python3 audit/audit_log.py --field agent=executor --field tool=Bash \\
        --field decision=allow
    echo '{"agent":"executor","tool":"Bash"}' | python3 audit/audit_log.py --stdin
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sign import canonical, sha256_hex, sign  # noqa: E402

LOG_PATH = Path(__file__).resolve().parent / "receipts.jsonl"
GENESIS = "0" * 64

# Fields we always stamp if the caller did not provide them.
_STD_FIELDS = ("agent", "role", "tool", "input_hash", "token_id",
               "decision", "policy_version", "diff_hash", "sandbox_id",
               "result_hash")


def _last_hash() -> str:
    if not LOG_PATH.exists():
        return GENESIS
    last = GENESIS
    with LOG_PATH.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                last = json.loads(line)["this_hash"]
            except (json.JSONDecodeError, KeyError):
                # A malformed/tampered tail line: keep the last good hash so a
                # fresh append still chains onto verifiable history.
                continue
    return last


def append_receipt(receipt: dict) -> dict:
    """Append one signed, chained receipt. Returns the full stored line."""
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    seq = _count_lines()
    body = {}
    # Stable set of fields first (None where absent) so receipts are uniform.
    for f in _STD_FIELDS:
        body[f] = receipt.get(f)
    # Any extra caller fields are kept too.
    for k, v in receipt.items():
        if k not in body:
            body[k] = v
    body["ts"] = receipt.get("ts") or _utc_now()
    body["seq"] = seq
    body["prev_hash"] = _last_hash()

    this_hash = sha256_hex(canonical(body))
    line = dict(body)
    line["this_hash"] = this_hash
    line["sig"] = sign(this_hash)

    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(line, sort_keys=True) + "\n")
    return line


def _count_lines() -> int:
    if not LOG_PATH.exists():
        return 0
    with LOG_PATH.open("r", encoding="utf-8") as fh:
        return sum(1 for line in fh if line.strip())


def _utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _main(argv: list[str]) -> int:
    receipt: dict = {}
    if "--stdin" in argv:
        try:
            receipt = json.load(sys.stdin)
        except json.JSONDecodeError:
            sys.stderr.write("audit_log: invalid JSON on stdin\n")
            return 1
    i = 0
    while i < len(argv):
        if argv[i] == "--field" and i + 1 < len(argv):
            k, _, v = argv[i + 1].partition("=")
            receipt[k] = v
            i += 2
        else:
            i += 1

    if not receipt:
        sys.stderr.write("audit_log: nothing to log (pass --field or --stdin)\n")
        return 1

    line = append_receipt(receipt)
    print(f"receipt #{line['seq']} written ({line['this_hash'][:12]}…)")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv[1:]))
