"""Contract candidate workflow."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def default_candidates() -> dict[str, Any]:
    return {"candidates": []}


def load_candidates(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    if not file_path.exists():
        return default_candidates()
    return {**default_candidates(), **json.loads(file_path.read_text())}


def write_candidates(path: str | Path, data: dict[str, Any]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")


def next_candidate_id(candidates: list[dict[str, Any]]) -> str:
    numbers = []
    for candidate in candidates:
        cid = str(candidate.get("id", ""))
        if cid.startswith("CAND-") and cid[5:].isdigit():
            numbers.append(int(cid[5:]))
    return f"CAND-{(max(numbers) + 1 if numbers else 1):04d}"


def upsert_candidates(existing: dict[str, Any], discovered: list[dict[str, Any]]) -> dict[str, Any]:
    old_by_key = {
        (candidate.get("file"), candidate.get("line"), candidate.get("reason")): candidate
        for candidate in existing.get("candidates", [])
    }
    result = list(existing.get("candidates", []))
    known_keys = set(old_by_key)
    next_id = next_candidate_id(result)
    next_num = int(next_id[5:])
    for candidate in discovered:
        key = (candidate.get("file"), candidate.get("line"), candidate.get("reason"))
        if key in known_keys:
            continue
        candidate = dict(candidate)
        candidate["id"] = f"CAND-{next_num:04d}"
        next_num += 1
        result.append(candidate)
        known_keys.add(key)
    return {"candidates": sorted(result, key=lambda item: item.get("id", ""))}


def find_candidate(data: dict[str, Any], candidate_id: str) -> dict[str, Any] | None:
    return next((candidate for candidate in data.get("candidates", []) if candidate.get("id") == candidate_id), None)
