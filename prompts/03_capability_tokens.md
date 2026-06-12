# Prompt 03 — Capability tokens

> Deck slide 9 ("Capability tokens: permission slips for actions").

## Paste this to Claude Code

Build a capability-token gateway under `gateway/`. The idea: agents do not
execute high-impact commands directly. An agent **proposes** an exact command on
an exact path; the gateway checks policy and task alignment and, if safe, mints
a **short-lived, single-use** token; a separate secure executor runs the command
only if the token matches exactly, has not expired, and has not been used.
Standard library only.

### `gateway/policy.py`
- `PROJECT_DIR` = the project root.
- `evaluate(command, path) -> (allowed: bool, reason: str)`:
  - Reject empty commands.
  - `DENIED` patterns (checked first, win): `rm -rf`, `sudo`, `curl`/`wget`,
    anything touching `.env`/`.ssh/`/`id_rsa`/`secrets/`, `git push`, and any
    shell chaining/redirection (`>`, `|`, `;`, `&&`, backtick, `$(`). A proposal
    must be a single clean command.
  - The path must resolve inside the project, else deny.
  - `ALLOWED` (allow-list, matched with `re.match`): `npm (test|run lint|run
    test|start)`, `node (--test|src/<file>.js)`, `git (diff|status|log)`, `ls`,
    `grep`. Anything not matched is denied by default.

### `gateway/token_gateway.py`
- Key at `gateway/keys/gateway.key` (32 random bytes, mode 0600, created on first
  use). `DEFAULT_TTL = 30` seconds. Ledger at `gateway/.token_ledger.jsonl`.
- Token format: `base64url(json_body)` + `"."` + `hmac_sha256_hex(body)`, where
  `body = {"cmd","path","exp": epoch+ttl,"nonce": 8-byte hex}`.
- `mint(cmd, path, ttl) -> token`: write a ledger line
  `{"nonce","status":"issued","cmd","exp"}`.
- `verify(token) -> (ok, body, reason)`: check signature (constant-time) and
  expiry (`now > exp` → "token expired"). Malformed → "malformed token".
- `is_used(nonce) -> bool` and `mark_used(nonce)`: single-use via the ledger
  (`status: "used"`).
- CLI: `propose "<command>" [path] [--ttl N]`. Run `policy.evaluate`; on deny
  print `DENIED — <reason>` and exit 1; on allow `mint` and print `APPROVED`,
  the command/path/expiry, the token, and the exact `secure_executor.py` line to
  run it.

### `gateway/secure_executor.py`
- CLI flags: `--token`, `--cmd`, `--path` (default `.`).
- `verify` the token; if bad print `DENIED — <reason>`, audit a deny, exit 1.
- If `is_used(nonce)` → `DENIED — token already used (single-use)`, exit 1.
- If `cmd`/`path` do not exactly match the signed `body` →
  `DENIED — command/path does not match what the token authorised` (show both),
  exit 1.
- Otherwise: `mark_used(nonce)` **before** running (burn even on failure), run
  the command with `subprocess.run(shlex.split(cmd), cwd=PROJECT_DIR/path,
  capture_output=True, timeout=120)`, print output, `emit_audit` an `allow`
  receipt with `token_id=nonce` and a `result_hash`, print the exit code,
  return it. (Audit via the same best-effort pattern: insert `audit/` on
  sys.path, skip if no key.)

### `gateway/README.md`
Document the propose → approve → token → execute → expire flow with the commands
above, and note this is the "simple version" (HMAC + local key); productionise
behind an MCP server / execution gateway with a KMS key.

### Token-gate hook — `hooks/pretool_token_gate.py`
(matcher `Bash`; already wired in `.claude/settings.json` from prompt 02.)
- High-impact `GATED` patterns: `npm run deploy`, `git push`, `docker
  push|run|build`, `kubectl`/`helm`, `npm publish`, `terraform apply|destroy`.
- On a hit: `emit_audit` a deny, then `block(...)` telling the agent to route it
  through the gateway (show the exact `python3 gateway/token_gateway.py propose
  "<cmd>" .` line). Do **not** add any "trusted marker" string that lets a
  command skip the gate — a string an agent can append is not an auth boundary;
  the secure executor runs commands as its own subprocess and never passes back
  through this hook anyway.

### Verify
```bash
OUT=$(python3 gateway/token_gateway.py propose "npm test" app --ttl 30); echo "$OUT"
TOKEN=$(echo "$OUT" | grep -oP 'token   : \K.*')
python3 gateway/secure_executor.py --token "$TOKEN" --cmd "npm test" --path app   # AUTHORISED, runs
python3 gateway/secure_executor.py --token "$TOKEN" --cmd "npm test" --path app   # DENIED (reuse)
python3 gateway/token_gateway.py propose "git push origin main" app               # DENIED (policy)
echo '{"tool_name":"Bash","tool_input":{"command":"npm run deploy"}}' | python3 hooks/pretool_token_gate.py ; echo $?  # BLOCK, exit 2
```
Then delete `gateway/.token_ledger.jsonl` and any live `audit/receipts.jsonl`.
