"""Conservative implementation scanner for AIR governance."""

from __future__ import annotations

import fnmatch
import re
from pathlib import Path
from typing import Any

from air_guard.core.diagnostics import Diagnostic

MARKER_RE = re.compile(r"AIR-CONTRACT:\s*([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+)")
BUSINESS_TERMS = (
    "calculate",
    "price",
    "discount",
    "validate",
    "approve",
    "reject",
    "allocate",
    "invoice",
    "payment",
    "status",
    "eligibility",
    "permission",
    "policy",
    "rule",
    "workflow",
    "limit",
    "threshold",
    "fee",
    "tax",
    "score",
    "risk",
)
EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx", ".php", ".sql", ".swift"}


def scan_code(
    root: str | Path,
    graph: dict[str, Any],
    paths: list[str],
    exclude: list[str],
    require_contract_markers: bool,
) -> tuple[list[Diagnostic], list[dict[str, Any]]]:
    root_path = Path(root)
    contract_ids = {contract["contract_id"] for contract in graph.get("contracts", [])}
    diagnostics: list[Diagnostic] = []
    candidates: list[dict[str, Any]] = []
    for file_path in _iter_files(root_path, paths, exclude):
        text = file_path.read_text(errors="ignore")
        rel = file_path.relative_to(root_path).as_posix()
        markers = MARKER_RE.findall(text)
        for line_no, line in enumerate(text.splitlines(), start=1):
            for marker in MARKER_RE.findall(line):
                if marker not in contract_ids:
                    diagnostics.append(Diagnostic("AIR-AGENT-004", "error", rel, line_no, max(1, line.find("AIR-CONTRACT") + 1), f"Unknown AIR-CONTRACT marker: {marker}"))
        lower = text.lower()
        if markers:
            continue
        matched_term = next((term for term in BUSINESS_TERMS if term in lower), None)
        if matched_term:
            line_no = _first_term_line(text, matched_term)
            reason = f"File contains business-like term '{matched_term}' and has no AIR-CONTRACT marker."
            severity = "error" if require_contract_markers else "warning"
            diagnostics.append(Diagnostic("AIR-AGENT-003", severity, rel, line_no, 1, reason))
            candidates.append(
                {
                    "status": "pending",
                    "source": "scan",
                    "file": rel,
                    "line": line_no,
                    "reason": reason,
                    "suggested_contract_name": _suggest_contract_name(matched_term, file_path),
                    "suggested_kind": "function",
                    "confidence": "heuristic",
                    "requires_user_decision": True,
                }
            )
    candidates.sort(key=lambda item: (item["file"], item["line"], item["reason"]))
    return diagnostics, candidates


def _iter_files(root: Path, paths: list[str], exclude: list[str]):
    for entry in paths:
        base = root / entry
        if not base.exists():
            continue
        if base.is_file():
            candidates = [base]
        else:
            candidates = [path for path in base.rglob("*") if path.is_file()]
        for path in candidates:
            rel = path.relative_to(root).as_posix()
            if path.suffix not in EXTENSIONS:
                continue
            if any(fnmatch.fnmatch(rel, pattern) for pattern in exclude):
                continue
            yield path


def _first_term_line(text: str, term: str) -> int:
    for line_no, line in enumerate(text.splitlines(), start=1):
        if term in line.lower():
            return line_no
    return 1


def _suggest_contract_name(term: str, file_path: Path) -> str:
    stem = re.sub(r"[^A-Za-z0-9]+", "_", file_path.stem).strip("_").lower()
    if stem and term not in stem:
        return f"{term}_{stem}"
    return stem or term
