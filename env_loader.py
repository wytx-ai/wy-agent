"""Shared .env loader for all Python services."""

import os
from pathlib import Path


def load_project_env(start_file: str) -> None:
    """Load the repository root .env without overriding existing env vars."""
    start_path = Path(start_file).resolve()
    candidates = [start_path.parent / ".env"]
    candidates.extend(parent / ".env" for parent in start_path.parents)
    env_path = next((path for path in candidates if path.exists()), None)
    if env_path is None:
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key:
            os.environ.setdefault(key, value)
