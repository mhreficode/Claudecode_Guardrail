# Capability-token gateway (slide 9)

High-security workflows do not let coding agents execute high-impact commands
directly. Instead the agent *proposes* an exact command on an exact path; a
dedicated gateway checks policy and task alignment, and if safe issues a
short-lived, single-use token. A separate secure executor runs the command only
if the token matches exactly.

## Flow

```
executor ── propose("npm test", app) ──▶ token_gateway
                                          │  policy.evaluate()
                                          ▼
                              APPROVED + capability token (TTL 30s, single-use)
                                          │
executor ── run(token, cmd, path) ──▶ secure_executor
                                          │  verify signature + expiry
                                          │  check exact cmd/path + not used
                                          ▼
                                     runs once, burns the token
```

## Use it

```bash
# 1. Propose. Denied proposals never get a token.
python3 gateway/token_gateway.py propose "npm test" app --ttl 30

# 2. Run the issued token (single-use, expires fast).
python3 gateway/secure_executor.py --token <TOKEN> --cmd "npm test" --path app
```

## Why it helps
A hijacked agent cannot simply run a new dangerous command. It must come back
through this isolated decision point, which is far harder to manipulate than the
agent's own context. The token authorises one exact command, once, briefly.

## Files
- `policy.py` — the allow-list / deny rules a proposal is checked against.
- `token_gateway.py` — mints, signs, and tracks tokens (`propose`).
- `secure_executor.py` — the only thing that runs a gated command.
- `keys/gateway.key` — local HMAC key (gitignored, created on first use).
- `.token_ledger.jsonl` — issued/used record enforcing single-use (gitignored).

This is the deck's "simple version": HMAC + a local key. Productionise by moving
token issuance behind an MCP server or execution gateway and the key into a KMS.
