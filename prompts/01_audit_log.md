# Prompt 01 — Signed, hash-chained audit log

> Deck slide 13 ("Cryptographic identity and auditability"). Built early so
> every later layer can emit receipts into it.

## Paste this to Claude Code

Build the audit layer under `audit/`. It is an append-only, hash-chained,
HMAC-signed JSONL log of agent actions — the deck's "simple version": start
with a local signed log, upgrade to KMS/Sigstore later without changing the
receipt shape. Python standard library only.

### Files

**`audit/sign.py`** — signing primitives:
- `KEY_PATH` = `audit/keys/audit.key`.
- `canonical(obj) -> bytes`: deterministic JSON (`sort_keys=True`,
  `separators=(",",":")`, utf-8).
- `sha256_hex(data) -> str`.
- `load_key() -> bytes`: read the key; raise `FileNotFoundError` with a hint to
  run keygen if missing.
- `sign(message, key=None) -> str`: hex HMAC-SHA256.
- `verify(message, signature, key=None) -> bool`: `hmac.compare_digest`.

**`audit/keygen.py`** — create the key:
- Insert the script's own dir on `sys.path`, then `from sign import KEY_PATH`.
- Make `audit/keys/`, refuse to overwrite unless `--force`, write 32 random
  bytes (`secrets.token_bytes(32)`) with mode `0600`. Print a confirmation.

**`audit/audit_log.py`** — the log:
- `LOG_PATH` = `audit/receipts.jsonl`; `GENESIS` = 64 zeros.
- `append_receipt(receipt: dict) -> dict`:
  - Build `body` starting with a fixed field set (each defaulting to `None` if
    absent): `agent, role, tool, input_hash, token_id, decision,
    policy_version, diff_hash, sandbox_id, result_hash`. Then copy any extra
    caller fields. Then set `body["ts"]` (UTC `%Y-%m-%dT%H:%M:%SZ`),
    `body["seq"]` (current line count), `body["prev_hash"]` (the previous
    line's `this_hash`, or `GENESIS`).
  - `this_hash = sha256_hex(canonical(body))`.
  - Stored line = `body` + `this_hash` + `sig = sign(this_hash)`. Append as one
    JSON line (`json.dumps(..., sort_keys=True)`).
  - Reading the previous hash must tolerate a malformed/tampered tail line
    (skip it, keep the last good hash).
- A CLI: `--field k=v` (repeatable) and `--stdin` (read a JSON receipt), then
  append and print `receipt #<seq> written (<first 12 of hash>…)`.
- Insert the script dir on `sys.path` so `from sign import …` works from any cwd.

**`audit/verify.py`** — verifier:
- `verify_chain(log_path) -> (ok: bool, messages: list[str])`. Walk from
  `GENESIS`. For each line: parse JSON; split off `this_hash`/`sig`; recompute
  `sha256_hex(canonical(body))` and compare to stored `this_hash`; check
  `body["prev_hash"]` equals the running previous hash; check
  `verify(this_hash, sig)`. On the first failure, append a precise message
  naming the line and the kind of break (content modified / broken chain /
  bad signature) and stop. On success append `chain OK — N receipt(s), all
  signatures valid`.
- CLI: optional `--log <path>` (default `LOG_PATH`). Print each message
  prefixed `OK   ` or `FAIL `. On failure also print
  `AUDIT INTEGRITY FAILURE — the log has been tampered with.` Exit `0` if ok,
  `1` if not.

**`audit/keys/.gitkeep`** — so the (gitignored) key dir exists.

### Verify
```bash
python3 audit/keygen.py
python3 audit/audit_log.py --field agent=executor --field tool=Bash --field decision=allow
echo '{"agent":"guardrail-subagent","tool":"Edit","decision":"deny"}' | python3 audit/audit_log.py --stdin
python3 audit/verify.py        # -> OK chain OK — 2 receipt(s) ... ; exit 0
# tamper test: change a field in line 1 of audit/receipts.jsonl, re-run verify
python3 audit/verify.py        # -> FAIL line 0: content hash mismatch ... ; exit 1
# then delete audit/receipts.jsonl so the live log starts clean
```
The key insight to demonstrate: you cannot edit history without breaking the
chain, or forge a line without the signing key.
