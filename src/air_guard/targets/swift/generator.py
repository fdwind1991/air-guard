"""Swift target projection."""

from __future__ import annotations

import json
from typing import Any

from air_guard.targets.base import GeneratedFile, TargetGenerator, enums, functions, records


class SwiftGenerator(TargetGenerator):
    target_name = "swift"
    supported_contract_kinds = ("enum", "record", "function")
    enforcement_levels = ("compile_time", "runtime", "documentation_only")

    def render(self, graph: dict[str, Any], out: str, tests: str | None = None) -> list[GeneratedFile]:
        lines = [self.header(graph, "//"), "import Foundation", ""]
        lines.append(f'let AIR_GRAPH_HASH = "{graph["graph_hash"]}"')
        lines.append("let AIR_CONTRACT_IDS = " + json.dumps([contract["contract_id"] for contract in graph["contracts"]]))
        for enum in enums(graph):
            lines.append("")
            lines.append(f"enum {enum['name']}: String, Codable {{")
            for value in enum["values"]:
                lines.append(f"    case {value}")
            lines.append("}")
        for record in records(graph):
            lines.append("")
            lines.append(f"struct {record['name']}: Codable {{")
            for field in record["fields"]:
                lines.append(f"    let {field['name']}: {_swift_type(field['type'])}")
            lines.append("}")
        for function in functions(graph):
            params = ", ".join(f"{param['name']}: {_swift_type(param['type'])}" for param in function["params"])
            lines.append("")
            lines.append(f"protocol {function['name'].title().replace('_', '')}Contract {{")
            lines.append(f"    func callAsFunction({params}) -> {_swift_type(function['return_type'])}")
            lines.append("}")
        return [GeneratedFile(f"{out}/Contracts.swift", "\n".join(lines) + "\n")]


def _swift_type(type_graph: dict[str, Any]) -> str:
    kind = type_graph["kind"]
    name = type_graph.get("name")
    if kind == "primitive":
        return {
            "string": "String",
            "int": "Int",
            "decimal": "Decimal",
            "money": "Decimal",
            "bool": "Bool",
            "uuid": "UUID",
            "email": "String",
            "date": "Date",
            "datetime": "Date",
        }[str(name)]
    if kind == "contract":
        return str(name)
    if kind == "list":
        return f"[{_swift_type(type_graph['of'])}]"
    if kind == "optional":
        return f"{_swift_type(type_graph['of'])}?"
    return "String"
