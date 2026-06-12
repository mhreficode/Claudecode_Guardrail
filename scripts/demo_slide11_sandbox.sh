#!/usr/bin/env bash
# Slide 11 — Disposable playground: run agent work in a throwaway container.
set -u
cd "$(dirname "$0")/.." || exit 1

echo "=== Slide 11: disposable Docker sandbox ==="
echo
echo "Running 'npm test' inside a throwaway container: no network, read-only"
echo "rootfs, dropped capabilities, memory/cpu/pid limits, auto-destroyed."
echo
python3 sandbox/run_in_sandbox.py --task "npm test"
rc=$?
echo
if [ "$rc" -eq 3 ]; then
  echo "(Docker was not reachable — clean skip. Start the daemon to demo this live.)"
else
  echo "The only thing that came back is the allowed result file. The playground"
  echo "is gone; the host, the real source tree, and any secrets were never exposed."
fi
