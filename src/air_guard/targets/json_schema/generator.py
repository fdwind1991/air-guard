"""JSON Schema target projection."""

from __future__ import annotations

import json
from typing import Any

from air_guard.targets.base import GeneratedFile, TargetGenerator, enums, records
from air_guard.version import AIR_VERSION


class JsonSchemaGenerator(TargetGenerator):
    target_name = "json-schema"
    supported_contract_kinds = ("enum", "record")
    unsupported_contract_kinds = ("function",)
    enforcement_levels = ("runtime", "documentation_only")

    def render(self, graph: dict[str, Any], out: str, tests: str | None = None) -> list[GeneratedFile]:
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": "https://air-guard.local/contracts.schema.json",
            "title": "AIR Guard Contracts",
            "x-air": {
                "air_version": AIR_VERSION,
                "generated_by": "AIR Guard. Do not edit manually.",
                "generator": "air-target-json-schema",
                "graph_hash": graph["graph_hash"],
                "source_hash": graph["source_hash"],
            },
            "$defs": {},
        }
        for enum in enums(graph):
            schema["$defs"][enum["name"]] = {
                "type": "string",
                "enum": enum["values"],
                "x-air-contract-id": enum["contract_id"],
            }
        for record in records(graph):
            schema["$defs"][record["name"]] = {
                "type": "object",
                "additionalProperties": False,
                "x-air-contract-id": record["contract_id"],
                "required": [field["name"] for field in record["fields"] if field["type"].get("kind") != "optional"],
                "properties": {
                    field["name"]: _json_schema_type(field["type"]) | {"x-air-constraints": field.get("constraints", [])}
                    for field in record["fields"]
                },
            }
        content = json.dumps(schema, sort_keys=True, indent=2) + "\n"
        return [GeneratedFile(f"{out}/contracts.schema.json", content)]


def _json_schema_type(type_graph: dict[str, Any]) -> dict[str, Any]:
    kind = type_graph["kind"]
    name = type_graph.get("name")
    if kind == "primitive":
        return {
            "string": {"type": "string"},
            "int": {"type": "integer"},
            "decimal": {"type": "number"},
            "money": {"type": "number"},
            "bool": {"type": "boolean"},
            "uuid": {"type": "string", "format": "uuid"},
            "email": {"type": "string", "format": "email"},
            "date": {"type": "string", "format": "date"},
            "datetime": {"type": "string", "format": "date-time"},
        }[str(name)]
    if kind == "contract":
        return {"$ref": f"#/$defs/{name}"}
    if kind == "list":
        return {"type": "array", "items": _json_schema_type(type_graph["of"])}
    if kind == "optional":
        inner = _json_schema_type(type_graph["of"])
        return {"anyOf": [inner, {"type": "null"}]}
    return {}
