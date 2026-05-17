"""Postgres-oriented SQL target projection."""

from __future__ import annotations

from typing import Any

from air_guard.targets.base import GeneratedFile, TargetGenerator, enums, records


class SqlGenerator(TargetGenerator):
    target_name = "sql"
    supported_contract_kinds = ("enum", "record")
    unsupported_contract_kinds = ("function",)
    enforcement_levels = ("database", "documentation_only")

    def render(self, graph: dict[str, Any], out: str, tests: str | None = None) -> list[GeneratedFile]:
        lines = [self.header(graph, "--")]
        for enum in enums(graph):
            values = ", ".join("'" + value.replace("'", "''") + "'" for value in enum["values"])
            lines.append(f"-- AIR-CONTRACT: {enum['contract_id']}")
            lines.append(f"CREATE TYPE {snake(enum['name'])} AS ENUM ({values});")
            lines.append("")
        for record in records(graph):
            lines.append(f"-- AIR-CONTRACT: {record['contract_id']}")
            lines.append(f"CREATE TABLE IF NOT EXISTS {snake(record['name'])} (")
            columns = []
            for field in record["fields"]:
                columns.append(f"  {snake(field['name'])} {_sql_type(field['type'])}")
            lines.append(",\n".join(columns))
            lines.append(");")
            lines.append("")
        return [GeneratedFile(f"{out}/contracts.sql", "\n".join(lines))]


def _sql_type(type_graph: dict[str, Any]) -> str:
    kind = type_graph["kind"]
    name = type_graph.get("name")
    if kind == "primitive":
        return {
            "string": "text",
            "int": "integer",
            "decimal": "numeric",
            "money": "numeric",
            "bool": "boolean",
            "uuid": "uuid",
            "email": "text",
            "date": "date",
            "datetime": "timestamptz",
        }[str(name)]
    if kind == "contract":
        return snake(str(name))
    if kind == "list":
        return "jsonb"
    if kind == "optional":
        return _sql_type(type_graph["of"])
    return "text"


def snake(name: str) -> str:
    result = []
    for index, char in enumerate(name):
        if char.isupper() and index:
            result.append("_")
        result.append(char.lower())
    return "".join(result)
