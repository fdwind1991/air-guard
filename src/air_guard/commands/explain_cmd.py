"""air explain command."""

from __future__ import annotations

import json

from air_guard.commands.common import load_checked_graph, load_project_config, parser_error_code, print_and_code
from air_guard.core.diagnostics import DiagnosticError


def run(args) -> int:
    try:
        config = load_project_config(args)
        _, graph, diagnostics = load_checked_graph(config)
        if any(d.severity == "error" for d in diagnostics):
            return print_and_code(diagnostics)
        summary = _summary(graph)
        if args.format == "json":
            print(json.dumps(summary, sort_keys=True, indent=2))
        else:
            print(f"# AIR Contract Summary\n")
            print(f"Graph hash: `{graph['graph_hash']}`\n")
            for contract in graph["contracts"]:
                print(f"- `{contract['contract_id']}` ({contract['kind']})")
                if contract["kind"] == "function":
                    print(f"  effects: {', '.join(contract.get('effects', []))}")
                    print(f"  ensures: {'; '.join(contract.get('ensures', []))}")
            print("\nImplementation files should reference AIR contract IDs with `AIR-CONTRACT:` markers.")
        return 0
    except DiagnosticError as exc:
        return parser_error_code(exc)
    except FileNotFoundError as exc:
        print(f"AIR-CONFIG-001 error {exc}")
        return 1


def _summary(graph):
    return {
        "graph_hash": graph["graph_hash"],
        "modules": sorted({contract["module"] for contract in graph["contracts"]}),
        "contract_ids": [contract["contract_id"] for contract in graph["contracts"]],
        "records": [contract for contract in graph["contracts"] if contract["kind"] == "record"],
        "enums": [contract for contract in graph["contracts"] if contract["kind"] == "enum"],
        "functions": [contract for contract in graph["contracts"] if contract["kind"] == "function"],
        "agent_instructions": [
            "Do not introduce business logic without an AIR contract.",
            "Use AIR-CONTRACT markers in business implementation files.",
            "Run air guard before continuing when contracts or implementation boundaries change.",
        ],
    }
