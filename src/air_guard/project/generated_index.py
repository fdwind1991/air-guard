"""Generated file metadata helpers."""

from __future__ import annotations

from pathlib import Path

from air_guard.core.hashing import sha256_text


def generated_file_hash(path: str | Path) -> str:
    return sha256_text(Path(path).read_text())
