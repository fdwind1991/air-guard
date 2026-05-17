"""AIR agent governance gate."""

from __future__ import annotations

from pathlib import Path

from air_guard.core.diagnostics import Diagnostic
from air_guard.core.parser import parse_file
from air_guard.core.checker import check_document
from air_guard.graph.contract_graph import build_contract_graph
from air_guard.graph.duplicate_detector import detect_duplicates
from air_guard.governance.agent_policy import validate_agent_policy
from air_guard.governance.assumption_gate import pending_candidate_diagnostics, similar_contract_gate
from air_guard.governance.code_scanner import scan_code
from air_guard.governance.review_report import ReviewReport
from air_guard.project.candidates import load_candidates, upsert_candidates, write_candidates
from air_guard.project.config import AirConfig
from air_guard.project.decisions import accepted_similar_pairs, load_decisions


def run_guard(config: AirConfig, check_generated: callable | None = None, write_scan: bool = True) -> ReviewReport:
    report = ReviewReport()
    try:
        document = parse_file(config.contract_path())
        check = check_document(document)
        for diagnostic in check.diagnostics:
            report.add(diagnostic)
        if not check.ok:
            return report
        graph = build_contract_graph(document)
    except Exception as exc:
        report.add(Diagnostic("AIR-CONFIG-002", "error", str(config.contract_path()), 1, 1, str(exc)))
        return report

    decisions = load_decisions(config.decisions_path())
    duplicate_findings = detect_duplicates(graph, config.governance.similarity_threshold, accepted_similar_pairs(decisions))
    for finding in duplicate_findings:
        report.add(finding.diagnostic(fail_on_similar=config.governance.block_similar_contracts))
    for diagnostic in similar_contract_gate(duplicate_findings, config.governance.block_similar_contracts):
        report.add(diagnostic, "NEEDS_USER_DECISION")

    if check_generated is not None:
        for diagnostic in check_generated(config, graph):
            if diagnostic.code.startswith("AIR-DRIFT") or diagnostic.code == "AIR-LOCK-001":
                report.add(diagnostic, "BLOCK")
            else:
                report.add(diagnostic)

    if config.governance.require_agent_policy:
        for diagnostic in validate_agent_policy(config.root):
            report.add(diagnostic, "NEEDS_USER_DECISION")

    scan_diagnostics, discovered = scan_code(
        config.root,
        graph,
        config.governance.business_logic.paths,
        config.governance.business_logic.exclude,
        config.governance.business_logic.require_contract_markers,
    )
    for diagnostic in scan_diagnostics:
        status = "NEEDS_USER_DECISION" if diagnostic.code == "AIR-AGENT-003" and config.governance.block_uncontracted_business_logic else None
        report.add(diagnostic, status)
    candidates = load_candidates(config.candidates_path())
    if write_scan and discovered:
        candidates = upsert_candidates(candidates, discovered)
        write_candidates(config.candidates_path(), candidates)
    if config.governance.require_decision_for_candidates:
        for diagnostic in pending_candidate_diagnostics(candidates, str(Path("air") / "contract_candidates.json")):
            report.add(diagnostic, "NEEDS_USER_DECISION")
    if not report.diagnostics:
        report.notes.append("AIR guard found no deterministic governance violations.")
    return report
