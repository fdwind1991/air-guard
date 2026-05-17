"""Project discovery helpers."""

from __future__ import annotations

from pathlib import Path


def find_project_root(start: str | Path = ".") -> Path | None:
    current = Path(start).resolve()
    for path in [current, *current.parents]:
        if (path / "air" / "air.toml").exists():
            return path
    return None
