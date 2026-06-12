# Disposable sandbox (slide 11)

Agent-generated code should not run directly on important infrastructure. This
runs it in a throwaway Docker container that is destroyed afterward.

## What the run looks like
1. The project's `app/` is copied into a fresh scratch dir (the original tree is
   never exposed to the container).
2. `docker run` with: no network, read-only rootfs, all capabilities dropped,
   `no-new-privileges`, and memory / cpu / pid limits + a timeout.
3. Output is captured; only files matching `policy.json` → `copy_back` are
   brought back, and only on a clean run.
4. The container (`--rm`) and the scratch dir are deleted.

## Use it
```bash
python3 sandbox/run_in_sandbox.py --task "npm test"
python3 sandbox/run_in_sandbox.py --task "npm run lint"
```

If the Docker daemon is not reachable it prints a clean "sandbox unavailable"
message and exits 3 — it never fakes success.

## Files
- `Dockerfile` — minimal `node:20-slim`, runs as the non-root `node` user.
- `policy.json` — limits and the copy-back allow-list.
- `run_in_sandbox.py` — builds (once), runs, copies back, destroys.
- `results/<sandbox-id>/` — what came back from a run (safe to delete).
- `.scratch/` — transient working copies (gitignored, deleted after each run).

## What this protects
The host machine, production systems, credentials, other repositories, and the
developer's own working tree. Let the agent experiment — in a playground you can
burn down.
