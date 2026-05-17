"""air scan command."""

from __future__ import annotations

from air_guard.commands.common import load_checked_graph, load_project_config, parser_error_code, print_and_code
from air_guard.core.diagnostics import DiagnosticError
from air_guard.governance.code_scanner import scan_code
from air_guard.project.candidates import load_candidates, upsert_candidates, write_candidates


def run(args) -> int:
    try:
        config = load_project_config(args)
        _, graph, diagnostics = load_checked_graph(config)
        if any(d.severity == "error" for d in diagnostics):
            return print_and_code(diagnostics)
        scan_diagnostics, discovered = scan_code(
            config.root,
            graph,
            config.governance.business_logic.paths,
            config.governance.business_logic.exclude,
            config.governance.business_logic.require_contract_markers,
        )
        candidates = upsert_candidates(load_candidates(config.candidates_path()), discovered)
        write_candidates(config.candidates_path(), candidates)
        print(f"Wrote {config.candidates_path()}")
        return print_and_code(scan_diagnostics)
    except DiagnosticError as exc:
        return parser_error_code(exc)
    except FileNotFoundError as exc:
        print(f"AIR-CONFIG-001 error {exc}")
        return 1
