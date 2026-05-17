"""AIR lockfile helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from air_guard.version import AIR_VERSION, GRAPH_SCHEMA_VERSION


def load_lockfile(path: str | Path) -> dict[str, Any] | None:
    file_path = Path(path)
    if not file_path.exists():
        return None
    return json.loads(file_path.read_text())


def write_lockfile(path: str | Path, lock: dict[str, Any]) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(json.dumps(lock, sort_keys=True, indent=2) + "\n")


def build_lockfile(source_path: str, source_hash: str, graph_hash: str, targets: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "air_version": AIR_VERSION,
        "graph_schema_version": GRAPH_SCHEMA_VERSION,
        "source_hash": source_hash,
        "graph_hash": graph_hash,
        "sources": [{"path": source_path, "source_hash": source_hash}],
        "targets": targets,
    }
