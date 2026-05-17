"""air duplicates command."""

from __future__ import annotations

from air_guard.commands.common import load_checked_graph, load_project_config, parser_error_code, print_and_code
from air_guard.core.diagnostics import DiagnosticError
from air_guard.graph.duplicate_detector import detect_duplicates
from air_guard.project.decisions import accepted_similar_pairs, load_decisions


def run(args) -> int:
    try:
        config = load_project_config(args)
        _, graph, diagnostics = load_checked_graph(config)
        if any(d.severity == "error" for d in diagnostics):
            return print_and_code(diagnostics)
        decisions = load_decisions(config.decisions_path())
        findings = detect_duplicates(graph, args.threshold or config.governance.similarity_threshold, accepted_similar_pairs(decisions))
        diagnostics = [finding.diagnostic(fail_on_similar=args.fail_on_similar or config.governance.block_similar_contracts) for finding in findings]
        if not diagnostics:
            print("No duplicate or similar contracts detected")
        return print_and_code(diagnostics)
    except DiagnosticError as exc:
        return parser_error_code(exc)
    except FileNotFoundError as exc:
        print(f"AIR-CONFIG-001 error {exc}")
        return 1
