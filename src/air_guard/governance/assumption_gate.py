"""Human decision gate checks."""

from __future__ import annotations

from typing import Any

from air_guard.core.diagnostics import Diagnostic


def pending_candidate_diagnostics(candidates: dict[str, Any], file: str = "air/contract_candidates.json") -> list[Diagnostic]:
    diagnostics = []
    for candidate in candidates.get("candidates", []):
        if candidate.get("status") == "pending" and candidate.get("requires_user_decision", False):
            diagnostics.append(Diagnostic("AIR-AGENT-005", "error", file, 1, 1, f"Candidate requires user decision: {candidate.get('id')} {candidate.get('reason')}"))
        if candidate.get("status") == "accepted" and candidate.get("requires_user_decision", False):
            diagnostics.append(Diagnostic("AIR-AGENT-005", "error", file, 1, 1, f"Accepted candidate still needs semantic confirmation: {candidate.get('id')}"))
    return diagnostics


def similar_contract_gate(findings: list[Any], fail_on_similar: bool) -> list[Diagnostic]:
    diagnostics = []
    if not fail_on_similar:
        return diagnostics
    for finding in findings:
        if finding.kind == "similar" and not finding.accepted:
            diagnostics.append(Diagnostic("AIR-AGENT-007", "error", "air/contracts.air", 1, 1, f"Similar contract requires user decision: {finding.left} and {finding.right}"))
    return diagnostics
