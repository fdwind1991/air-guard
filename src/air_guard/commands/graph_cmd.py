"""air graph command."""

from __future__ import annotations

from pathlib import Path

from air_guard.commands.common import load_project_config, parser_error_code, print_and_code
from air_guard.core.diagnostics import DiagnosticError
from air_guard.core.parser import parse_file
from air_guard.core.checker import check_document
from air_guard.graph.contract_graph import build_contract_graph, graph_to_json


def run(args) -> int:
    try:
        config = load_project_config(args)
        document = parse_file(config.contract_path())
        check = check_document(document)
        if not check.ok:
            return print_and_code(check.diagnostics)
        output = graph_to_json(build_contract_graph(document))
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(output)
        else:
            print(output, end="")
        return 0
    except DiagnosticError as exc:
        return parser_error_code(exc)
    except FileNotFoundError as exc:
        print(f"AIR-CONFIG-001 error {exc}")
        return 1
