"""air check command."""

from __future__ import annotations

from air_guard.commands.common import checked_graph_from_file, load_project_config, parser_error_code, print_and_code
from air_guard.core.diagnostics import DiagnosticError


def run(args) -> int:
    try:
        if args.contract_file:
            _, _, diagnostics = checked_graph_from_file(args.contract_file)
        else:
            config = load_project_config(args)
            _, _, diagnostics = checked_graph_from_file(config.contract_path())
        if not diagnostics:
            print("AIR check passed")
        return print_and_code(diagnostics)
    except DiagnosticError as exc:
        return parser_error_code(exc)
    except FileNotFoundError as exc:
        print(f"AIR-CONFIG-001 error {exc}")
        return 1
