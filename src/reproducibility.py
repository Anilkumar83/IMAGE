"""
Module: reproducibility.py
==========================
Captures environment, git commit, Python/NumPy versions, and deterministic seeds
for reproducible Phase 1 experiments.
"""

from __future__ import annotations
import os
import platform
import subprocess
import numpy as np


SOFTWARE_VERSION = "1.1.0-phase1"


def get_git_commit_hash(repo_dir: str | None = None) -> str:
    """Return current git HEAD commit hash, or 'unknown' if unavailable."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_dir or os.getcwd(),
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=3,
        )
        return out.strip()
    except Exception:
        return "unknown"


def get_environment_info(repo_dir: str | None = None, seed: int = 42) -> dict:
    """Return structured reproducibility metadata for the current runtime."""
    return {
        "software_version": SOFTWARE_VERSION,
        "git_commit": get_git_commit_hash(repo_dir),
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "platform": platform.platform(),
        "random_seed": int(seed),
    }
