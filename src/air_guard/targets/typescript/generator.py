"""TypeScript target projection."""

from __future__ import annotations

import json
from typing import Any

from air_guard.targets.base import GeneratedFile, TargetGenerator, enums, functions, records, type_name


class TypeScriptGenerator(TargetGenerator):
    target_name = "typescript"
    supported_contract_kinds = ("enum", "record", "function")
    enforcement_levels = ("compile_time", "runtime", "documentation_only")

    def render(self, graph: dict[str, Any], out: str, tests: str | None = None) -> list[GeneratedFile]:
        lines = [self.header(graph, "//")]
        lines.append(f'export const AIR_GRAPH_HASH = "{graph["graph_hash"]}";')
        lines.append("export const AIR_CONTRACT_IDS = " + json.dumps([c["contract_id"] for c in graph["contracts"]], indent=2) + " as const;")
        for enum in enums(graph):
            values = " | ".join(json.dumps(value) for value in enum["values"])
            lines.append(f"export type {enum['name']} = {values};")
            lines.append(f'export const {enum["name"]}ContractId = "{enum["contract_id"]}";')
        for record in records(graph):
            lines.append(f"export interface {record['name']} {{")
            for field in record["fields"]:
                lines.append(f"  {field['name']}: {_ts_type(field['type'])};")
            lines.append("}")
            lines.append(f'export const {record["name"]}ContractId = "{record["contract_id"]}";')
        lines.append("export const AIR_FUNCTION_CONTRACTS = " + json.dumps([{k: f[k] for k in ("contract_id", "name", "effects", "requires", "ensures")} for f in functions(graph)], indent=2) + " as const;")
        lines.append("export function assertAirContractId(contractId: string): void {")
        lines.append("  if (!(AIR_CONTRACT_IDS as readonly string[]).includes(contractId)) throw new Error(`Unknown AIR contract: ${contractId}`);")
        lines.append("}")
        return [GeneratedFile(f"{out}/contracts.ts", "\n".join(lines) + "\n")]


def _ts_type(type_graph: dict[str, Any]) -> str:
    kind = type_graph["kind"]
    name = type_graph.get("name")
    if kind == "primitive":
        return {
            "string": "string",
            "int": "number",
            "decimal": "number",
            "money": "number",
            "bool": "boolean",
            "uuid": "string",
            "email": "string",
            "date": "string",
            "datetime": "string",
        }[str(name)]
    if kind == "contract":
        return str(name)
    if kind == "list":
        return f"Array<{_ts_type(type_graph['of'])}>"
    if kind == "optional":
        return f"{_ts_type(type_graph['of'])} | null"
    return "unknown"
