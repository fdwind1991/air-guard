"""Python target projection."""

from __future__ import annotations

import json
from typing import Any

from air_guard.targets.base import GeneratedFile, TargetGenerator, enums, functions, records, type_name


class PythonGenerator(TargetGenerator):
    target_name = "python"
    supported_contract_kinds = ("enum", "record", "function")
    enforcement_levels = ("runtime", "test_time", "documentation_only")

    def render(self, graph: dict[str, Any], out: str, tests: str | None = None) -> list[GeneratedFile]:
        lines = [self.header(graph, "#")]
        lines.extend(["from __future__ import annotations", "", "from dataclasses import dataclass", "from decimal import Decimal", "from enum import Enum", "from typing import Any, Protocol", ""])
        lines.append(f'AIR_GRAPH_HASH = "{graph["graph_hash"]}"')
        lines.append("AIR_CONTRACT_IDS = " + repr([c["contract_id"] for c in graph["contracts"]]))
        for enum in enums(graph):
            lines.append("")
            lines.append(f"class {enum['name']}(str, Enum):")
            for value in enum["values"]:
                lines.append(f"    {value.upper()} = {value!r}")
        for record in records(graph):
            lines.append("")
            lines.append("@dataclass(frozen=True)")
            lines.append(f"class {record['name']}:")
            if record["fields"]:
                for field in record["fields"]:
                    lines.append(f"    {field['name']}: {_py_type(field['type'])}")
            else:
                lines.append("    pass")
        for function in functions(graph):
            lines.append("")
            lines.append(f"class {function['name'].title().replace('_', '')}Contract(Protocol):")
            params = ", ".join(f"{param['name']}: {_py_type(param['type'])}" for param in function["params"])
            lines.append(f"    def __call__(self, {params}) -> {_py_type(function['return_type'])}: ...")
        lines.append("")
        lines.append("AIR_FUNCTION_CONTRACTS = " + json.dumps([{k: f[k] for k in ("contract_id", "name", "effects", "requires", "ensures")} for f in functions(graph)], indent=2))
        files = [GeneratedFile(f"{out}/contracts.py", "\n".join(lines) + "\n")]
        if tests:
            test_lines = [
                self.header(graph, "#"),
                "from pathlib import Path",
                "import importlib.util",
                "import sys",
                "",
                "def test_air_graph_hash_present():",
                "    module_path = Path('src/generated/air_py/contracts.py')",
                "    spec = importlib.util.spec_from_file_location('generated_air_contracts', module_path)",
                "    module = importlib.util.module_from_spec(spec)",
                "    assert spec and spec.loader",
                "    sys.modules['generated_air_contracts'] = module",
                "    spec.loader.exec_module(module)",
                f"    assert module.AIR_GRAPH_HASH == {graph['graph_hash']!r}",
                "",
            ]
            files.append(GeneratedFile(f"{tests}/test_contracts.py", "\n".join(test_lines)))
        return files


def _py_type(type_graph: dict[str, Any]) -> str:
    kind = type_graph["kind"]
    name = type_graph.get("name")
    if kind == "primitive":
        return {
            "string": "str",
            "int": "int",
            "decimal": "Decimal",
            "money": "Decimal",
            "bool": "bool",
            "uuid": "str",
            "email": "str",
            "date": "str",
            "datetime": "str",
        }[str(name)]
    if kind == "contract":
        return str(name)
    if kind == "list":
        return f"list[{_py_type(type_graph['of'])}]"
    if kind == "optional":
        return f"{_py_type(type_graph['of'])} | None"
    return "Any"
