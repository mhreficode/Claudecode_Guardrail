# Signed, hash-chained audit log (slide 13)

Every agent action should leave a receipt, and the log of receipts should be
hard to tamper with after the fact. This is the "simple version" the deck
recommends starting from: append-only JSONL, each line hash-chained to the last
and HMAC-signed with a local key. Upgrade to KMS / Sigstore later without
changing the receipt shape.

## A receipt
Each line records: agent, role, tool, input hash, capability-token id, decision,
policy version, diff hash, sandbox id, result hash, timestamp — plus the chain
fields `seq`, `prev_hash`, `this_hash`, and `sig`.

- `this_hash` = sha256 of the canonical receipt body (its fields + seq + prev_hash).
- `prev_hash` links each line to the one before (genesis = 64 zeros).
- `sig` = HMAC-SHA256 of `this_hash` with the local signing key.

So you cannot edit or drop a past line without breaking every line after it, and
you cannot forge a line without the key.

## Use it
```bash
python3 audit/keygen.py                 # create the local signing key (once)
python3 audit/audit_log.py --field agent=executor --field tool=Bash --field decision=allow
python3 audit/verify.py                 # walk the chain, check every signature
```
The hooks feed this automatically: `posttool_audit.py` logs every tool call, and
the guard hooks log their block decisions.

## Files
- `sign.py` — canonical encoding, hashing, the HMAC signing/verify primitives.
- `keygen.py` — creates `keys/audit.key` (0600, gitignored).
- `audit_log.py` — `append_receipt()` and a CLI.
- `verify.py` — chain + signature verification; reports the first break.
- `receipts.jsonl` — the live log (gitignored).

## Why it matters
You can prove which agent did what, replay security decisions, detect
unauthorised changes, and build compliance and incident reports.
