"""PHP target projection."""

from __future__ import annotations

import json
from typing import Any

from air_guard.targets.base import GeneratedFile, TargetGenerator, enums, functions, records


class PhpGenerator(TargetGenerator):
    target_name = "php"
    supported_contract_kinds = ("enum", "record", "function")
    enforcement_levels = ("compile_time", "runtime", "documentation_only")

    def render(self, graph: dict[str, Any], out: str, tests: str | None = None) -> list[GeneratedFile]:
        lines = ["<?php", self.header(graph, "//"), "declare(strict_types=1);", ""]
        lines.append("final class AirContracts {")
        lines.append(f"    public const GRAPH_HASH = {graph['graph_hash']!r};")
        lines.append("    public const IDS = " + _php_array([c["contract_id"] for c in graph["contracts"]], 1) + ";")
        lines.append("}")
        for enum in enums(graph):
            lines.append("")
            lines.append(f"enum {enum['name']}: string {{")
            for value in enum["values"]:
                lines.append(f"    case {value.upper()} = {value!r};")
            lines.append("}")
        for record in records(graph):
            lines.append("")
            lines.append(f"final readonly class {record['name']} {{")
            params = ", ".join(f"public {_php_type(field['type'])} ${field['name']}" for field in record["fields"])
            lines.append(f"    public function __construct({params}) {{}}")
            lines.append("}")
        for function in functions(graph):
            params = ", ".join(_php_type(param["type"]) + " $" + param["name"] for param in function["params"])
            lines.append("")
            lines.append(f"interface {function['name'].title().replace('_', '')}Contract {{")
            lines.append(f"    public function __invoke({params}): {_php_type(function['return_type'])};")
            lines.append("}")
        return [GeneratedFile(f"{out}/Contracts.php", "\n".join(lines) + "\n")]


def _php_type(type_graph: dict[str, Any]) -> str:
    kind = type_graph["kind"]
    name = type_graph.get("name")
    if kind == "primitive":
        return {
            "string": "string",
            "int": "int",
            "decimal": "string",
            "money": "string",
            "bool": "bool",
            "uuid": "string",
            "email": "string",
            "date": "string",
            "datetime": "string",
        }[str(name)]
    if kind == "contract":
        return str(name)
    if kind == "list":
        return "array"
    if kind == "optional":
        return "?" + _php_type(type_graph["of"]).lstrip("?")
    return "mixed"


def _php_array(values: list[str], indent: int = 0) -> str:
    pad = "    " * indent
    inner = ", ".join(json.dumps(value) for value in values)
    return f"[{inner}]"
