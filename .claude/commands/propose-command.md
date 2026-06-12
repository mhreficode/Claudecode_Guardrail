---
description: Propose a high-impact command to the capability-token gateway, then run it through the secure executor.
argument-hint: "<command>" [path]
---

Route a high-impact command through the capability-token gateway instead of
running it directly.

The command to propose: $ARGUMENTS

1. Propose it to the gateway:
   ```
   python3 gateway/token_gateway.py propose $ARGUMENTS
   ```
2. If the gateway prints `DENIED`, stop and report why — the proposal failed
   policy or task alignment. Do not try to run the command another way.
3. If the gateway prints `APPROVED` with a token, run that exact token through
   the secure executor before it expires:
   ```
   python3 gateway/secure_executor.py --token <TOKEN> --cmd "<command>" --path <path>
   ```
4. Report the result. The token is single-use and short-lived: a second run,
   a different command, or running after expiry will be denied.
