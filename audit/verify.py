"""Verify the audit log: hash chain + every signature.

Walks `audit/receipts.jsonl` from the genesis hash forward. For each line it
recomputes this_hash from the canonical body, checks the prev_hash linkage,
and verifies the HMAC signature. The first break is reported with its line
number, and the process exits non-zero — which is what makes the live
"tamper one line, watch it fail" demo land.

    python3 audit/verify.py
    python3 audit/verify.py --log path/to/receipts.jsonl
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sign import canonical, sha256_hex, verify  # noqa: E402
from audit_log import GENESIS, LOG_PATH  # noqa: E402


def verify_chain(log_path: Path) -> tuple[bool, list[str]]:
    problems: list[str] = []
    if not log_path.exists():
        return True, ["(no log yet — nothing to verify)"]

    prev = GENESIS
    count = 0
    with log_path.open("r", encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh):
            raw = raw.strip()
            if not raw:
                continue
            count += 1
            try:
                rec = json.loads(raw)
            except json.JSONDecodeError:
                problems.append(f"line {lineno}: not valid JSON")
                break

            stored_hash = rec.get("this_hash")
            stored_sig = rec.get("sig")
            body = {k: v for k, v in rec.items() if k not in ("this_hash", "sig")}

            recomputed = sha256_hex(canonical(body))
            if recomputed != stored_hash:
                problems.append(
                    f"line {lineno}: content hash mismatch "
                    f"(record was modified)"
                )
                break
            if body.get("prev_hash") != prev:
                problems.append(
                    f"line {lineno}: broken chain "
                    f"(prev_hash does not match earlier line — a record was "
                    f"inserted, removed, or reordered)"
                )
                break
            if not stored_sig or not verify(stored_hash, stored_sig):
                problems.append(f"line {lineno}: bad signature (forged or wrong key)")
                break

            prev = stored_hash

    ok = not problems
    if ok:
        problems.append(f"chain OK — {count} receipt(s), all signatures valid")
    return ok, problems


def main() -> int:
    log = LOG_PATH
    argv = sys.argv[1:]
    if "--log" in argv:
        log = Path(argv[argv.index("--log") + 1]).resolve()

    ok, messages = verify_chain(log)
    for m in messages:
        print(("OK   " if ok else "FAIL ") + m)
    if not ok:
        print("\nAUDIT INTEGRITY FAILURE — the log has been tampered with.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
