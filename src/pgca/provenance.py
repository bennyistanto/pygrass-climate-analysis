"""Checksums and code state for the manifest of Chapter 6."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path


def sha256(path) -> str:
    """SHA-256 of a file, read in 1 MB pieces."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_entry(path, **extra) -> dict:
    """Name, size and SHA-256 of a file, plus any extra fields."""
    path = Path(path)
    return {"file": path.name, "bytes": path.stat().st_size, "sha256": sha256(path), **extra}


def git_state(root) -> dict:
    """Commit of the repository at `root` and whether the working tree has uncommitted changes.

    Returns {"commit": None, ...} when git or the repository is not available.
    """
    def run(*args):
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()

    try:
        changed = run("--no-optional-locks", "status", "--porcelain").splitlines()  # no index write (OneDrive)
        return {"commit": run("rev-parse", "HEAD"), "uncommitted_changes": len(changed)}
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "uncommitted_changes": None}
