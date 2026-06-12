"""Create the local audit signing key.

Generates 32 random bytes into `audit/keys/audit.key` with 0600 permissions.
Refuses to overwrite an existing key unless --force is passed, so you never
silently invalidate a chain that was signed with the old key.

    python3 audit/keygen.py
    python3 audit/keygen.py --force
"""

from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sign import KEY_PATH


def main() -> int:
    force = "--force" in sys.argv[1:]
    KEY_PATH.parent.mkdir(parents=True, exist_ok=True)

    if KEY_PATH.exists() and not force:
        print(f"key already exists at {KEY_PATH} (use --force to replace)")
        return 0

    key = secrets.token_bytes(32)
    # Write restricted from the start: open with 0600, then write.
    fd = os.open(KEY_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(key)
    os.chmod(KEY_PATH, 0o600)
    print(f"wrote 32-byte signing key to {KEY_PATH} (mode 600)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
