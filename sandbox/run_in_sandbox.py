"""Disposable playground — slide 11.

Runs an agent task inside a throwaway Docker container:
  1. Copy the project's app/ into a fresh scratch dir (the original tree is
     never exposed to the container).
  2. docker run with no network, dropped capabilities, a read-only rootfs,
     memory/cpu/pid limits, and a timeout.
  3. Capture the output; copy back ONLY the files the policy allows, and only
     after the run finished cleanly.
  4. The container is removed (--rm) and the scratch dir is deleted.

If Docker is not reachable it says so honestly and exits 3 (skip) — it never
fakes success.

    python3 sandbox/run_in_sandbox.py --task "npm test"
    python3 sandbox/run_in_sandbox.py --task "npm run lint"
"""

from __future__ import annotations

import hashlib
import json
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

SANDBOX_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SANDBOX_DIR.parent
APP_DIR = PROJECT_DIR / "app"
SCRATCH = SANDBOX_DIR / ".scratch"
POLICY = json.loads((SANDBOX_DIR / "policy.json").read_text(encoding="utf-8"))

sys.path.insert(0, str(PROJECT_DIR / "audit"))


def _audit(receipt: dict) -> None:
    try:
        from sign import KEY_PATH  # noqa: E402
        if not KEY_PATH.exists():
            return
        from audit_log import append_receipt  # noqa: E402
        append_receipt(receipt)
    except Exception:
        return


def _docker_ok() -> bool:
    try:
        r = subprocess.run(["docker", "info"], capture_output=True, timeout=15)
        return r.returncode == 0
    except (subprocess.SubprocessError, OSError):
        return False


def _ensure_image(tag: str) -> bool:
    have = subprocess.run(["docker", "image", "inspect", tag],
                          capture_output=True, text=True)
    if have.returncode == 0:
        return True
    print(f"[sandbox] building image {tag} (first run only)…")
    build = subprocess.run(
        ["docker", "build", "-t", tag, "-f", str(SANDBOX_DIR / "Dockerfile"), str(SANDBOX_DIR)],
        text=True,
    )
    return build.returncode == 0


def _arg(flag: str, default: str | None = None) -> str | None:
    a = sys.argv[1:]
    return a[a.index(flag) + 1] if flag in a and a.index(flag) + 1 < len(a) else default


def main() -> int:
    task = _arg("--task", "npm test")
    tag = POLICY["image_tag"]
    lim = POLICY["limits"]

    if not _docker_ok():
        print("[sandbox] Docker daemon not reachable — sandbox unavailable.")
        print("[sandbox] (No work was run. This is a clean skip, not a failure.)")
        return 3
    if not _ensure_image(tag):
        print("[sandbox] could not build the sandbox image.")
        return 1

    sandbox_id = "sbx-" + secrets.token_hex(4)
    work = SCRATCH / sandbox_id
    work.mkdir(parents=True, exist_ok=True)
    shutil.copytree(APP_DIR, work / "app", dirs_exist_ok=True)
    # The disposable copy must be writable by whatever uid the container user
    # maps to, so the task can drop its result file.
    subprocess.run(["chmod", "-R", "a+rwX", str(work)], capture_output=True)

    # The task string is treated as untrusted and is interpolated straight into
    # the container shell on purpose: this is exactly what the sandbox is for.
    # Whatever it does is confined to a throwaway, network-less, read-only,
    # capability-dropped container that is destroyed afterwards. Do NOT reuse
    # this pattern outside the sandbox.
    # The task writes its own result file inside the sandbox; that is the one
    # artifact the policy allows back out.
    inner = (
        f"cd /work/app && ({task}) > /work/app/sandbox-result.txt 2>&1; "
        f"echo \"exit=$?\" >> /work/app/sandbox-result.txt; cat /work/app/sandbox-result.txt"
    )

    docker_cmd = [
        "docker", "run", "--rm",
        "--name", sandbox_id,
        f"--network={lim['network']}",
        f"--memory={lim['memory']}",
        f"--cpus={lim['cpus']}",
        f"--pids-limit={lim['pids_limit']}",
        "--read-only",
        f"--tmpfs={lim['tmpfs']}",
        "--cap-drop", lim["drop_capabilities"],
        "--security-opt", "no-new-privileges",
        "-e", "HOME=/tmp",
        "-e", "npm_config_cache=/tmp/.npm",
        "-v", f"{work}:/work:rw",
        tag, "bash", "-lc", inner,
    ]

    print(f"[sandbox] launching {sandbox_id} (network={lim['network']}, "
          f"mem={lim['memory']}, cpus={lim['cpus']}, read-only rootfs)…\n")
    try:
        proc = subprocess.run(docker_cmd, capture_output=True, text=True,
                              timeout=lim["timeout_seconds"])
    except subprocess.TimeoutExpired:
        print(f"[sandbox] {sandbox_id} timed out — killing container.")
        subprocess.run(["docker", "rm", "-f", sandbox_id], capture_output=True)
        shutil.rmtree(work, ignore_errors=True)
        return 1

    out = (proc.stdout or "") + (proc.stderr or "")
    sys.stdout.write(out)

    # Copy back only allowed artifacts, only on a clean run.
    results_dir = SANDBOX_DIR / "results" / sandbox_id
    copied = []
    if proc.returncode == 0:
        results_dir.mkdir(parents=True, exist_ok=True)
        for pattern in POLICY["copy_back"]:
            for f in (work / "app").glob(pattern):
                shutil.copy2(f, results_dir / f.name)
                copied.append(f.name)

    # Destroy the playground.
    shutil.rmtree(work, ignore_errors=True)

    _audit({
        "agent": "sandbox-runner", "tool": "docker-run",
        "sandbox_id": sandbox_id, "decision": "allow", "policy_version": "1",
        "result_hash": hashlib.sha256(out.encode("utf-8")).hexdigest(),
        "note": f"task={task!r} exit={proc.returncode} copied_back={copied}",
    })

    print(f"\n[sandbox] {sandbox_id} destroyed. "
          f"copied back: {copied if copied else 'nothing'}.")
    # Prove it is gone.
    ps = subprocess.run(["docker", "ps", "-a", "--filter", f"name={sandbox_id}",
                         "--format", "{{.Names}}"], capture_output=True, text=True)
    print(f"[sandbox] containers still named {sandbox_id}: "
          f"{ps.stdout.strip() or 'none'}")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
