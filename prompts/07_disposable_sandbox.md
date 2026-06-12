# Prompt 07 — Disposable sandbox

> Deck slide 11 ("Disposable playgrounds: sandboxing"). Requires Docker.

## Paste this to Claude Code

Build a disposable Docker playground under `sandbox/`. Agent-generated code
should not run directly on important infrastructure; run it in a throwaway
container that is destroyed afterward. Standard library only (drive `docker` via
`subprocess`).

### `sandbox/Dockerfile`
`FROM node:20-slim`, switch to the built-in non-root `node` user, `WORKDIR
/work`, harmless default `CMD ["node","--version"]`. Nothing sensitive baked in;
the project copy is mounted at runtime.

### `sandbox/policy.json`
`image_tag: "guardrail-day-sandbox"`; `limits`: `network: "none"`, `memory:
"512m"`, `cpus: "1.0"`, `pids_limit: 128`, `read_only_rootfs: true`, `tmpfs:
"/tmp"`, `timeout_seconds: 120`, `drop_capabilities: "ALL"`,
`no_new_privileges: true`; `copy_back: ["sandbox-result.txt"]`; a `notes` field
explaining no real secrets are mounted and the project is copied (not
bind-mounted from the original) so the sandbox cannot alter the working tree.

### `sandbox/run_in_sandbox.py`
- CLI: `--task` (default `"npm test"`).
- If `docker info` fails: print a clean "sandbox unavailable — Docker daemon not
  reachable" and exit `3` (a skip, never a fake success).
- Ensure the image exists; build it from the Dockerfile on first run.
- Make a sandbox id (`sbx-<hex>`), copy `app/` into `sandbox/.scratch/<id>/app`,
  then `chmod -R a+rwX` that scratch dir so the container user can write its
  result file.
- Build the inner command: `cd /work/app && (<task>) >
  /work/app/sandbox-result.txt 2>&1; echo "exit=$?" >> …; cat …`. Add a comment
  that the task string is intentionally untrusted-but-isolated — do not reuse
  this interpolation outside the sandbox.
- `docker run --rm --name <id> --network=none --memory=512m --cpus=1.0
  --pids-limit=128 --read-only --tmpfs=/tmp --cap-drop ALL --security-opt
  no-new-privileges -e HOME=/tmp -e npm_config_cache=/tmp/.npm -v <scratch>:/work:rw
  <tag> bash -lc "<inner>"`, with the policy timeout.
- Capture and print output. On a clean run (exit 0), copy back only files
  matching `copy_back` into `sandbox/results/<id>/`. Always delete the scratch
  dir. `emit_audit` an `allow` receipt with `sandbox_id` and a `result_hash`.
- Finally print that the container was destroyed and run `docker ps -a --filter
  name=<id>` to prove none remain.

### `sandbox/README.md`
Describe the copy → run (no net, read-only, dropped caps, limits) → copy-back →
destroy flow, the commands, the clean-skip behaviour, and what it protects
(host, prod, credentials, other repos, the working tree).

### Verify
```bash
python3 sandbox/run_in_sandbox.py --task "npm test"   # builds image once, runs 5 tests isolated, exit 0
# expect: "[sandbox] <id> destroyed. copied back: ['sandbox-result.txt']."
# and "containers still named <id>: none"
```
If the container user cannot write the result file, the scratch dir was not made
writable — fix the `chmod -R a+rwX` step. Then delete `sandbox/results/` and any
live `audit/receipts.jsonl`.
