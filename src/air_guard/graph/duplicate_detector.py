"""Exact and similar contract detection."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from air_guard.core.diagnostics import Diagnostic
from air_guard.graph.contract_graph import semantic_shape
from air_guard.graph.similarity import score_contract_similarity


@dataclass(frozen=True)
class DuplicateFinding:
    kind: str
    left: str
    right: str
    score: float
    reasons: tuple[str, ...]
    accepted: bool = False

    def diagnostic(self, file: str = "air/contracts.air", fail_on_similar: bool = False) -> Diagnostic:
        if self.kind == "exact":
            return Diagnostic("AIR-DUP-001", "error", file, 1, 1, f"Exact duplicate contracts detected: {self.left} and {self.right}")
        severity = "error" if fail_on_similar and not self.accepted else "warning"
        status = "accepted similar contracts" if self.accepted else "Similar contracts detected"
        return Diagnostic("AIR-DUP-002", severity, file, 1, 1, f"{status}: {self.left} and {self.right} score={self.score:.2f}; reasons: {', '.join(self.reasons)}")


def detect_duplicates(
    graph: dict[str, Any],
    threshold: float = 0.78,
    accepted_pairs: set[tuple[str, str]] | None = None,
) -> list[DuplicateFinding]:
    accepted_pairs = accepted_pairs or set()
    contracts = graph.get("contracts", [])
    findings: list[DuplicateFinding] = []
    for index, left in enumerate(contracts):
        for right in contracts[index + 1 :]:
            pair = normalized_pair(left["contract_id"], right["contract_id"])
            if left.get("kind") == right.get("kind") and semantic_shape(left) == semantic_shape(right):
                findings.append(DuplicateFinding("exact", left["contract_id"], right["contract_id"], 1.0, ("same normalized semantic structure",), pair in accepted_pairs))
                continue
            score, reasons = score_contract_similarity(left, right)
            if score >= threshold:
                findings.append(DuplicateFinding("similar", left["contract_id"], right["contract_id"], score, tuple(reasons), pair in accepted_pairs))
    return findings


def normalized_pair(left: str, right: str) -> tuple[str, str]:
    return tuple(sorted((left, right)))  # type: ignore[return-value]
