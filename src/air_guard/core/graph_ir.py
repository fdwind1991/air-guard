"""Small graph IR helpers used by graph generation and target adapters."""

from __future__ import annotations

from air_guard.core.ast_nodes import TypeRef


def type_to_graph(type_ref: TypeRef, primitives: set[str]) -> dict[str, object]:
    if type_ref.name == "list":
        return {"kind": "list", "of": type_to_graph(type_ref.args[0], primitives)}
    if type_ref.name == "optional":
        return {"kind": "optional", "of": type_to_graph(type_ref.args[0], primitives)}
    if type_ref.name in primitives:
        return {"kind": "primitive", "name": type_ref.name}
    return {"kind": "contract", "name": type_ref.name}


def type_name(type_graph: dict[str, object]) -> str:
    kind = type_graph.get("kind")
    if kind in {"primitive", "contract"}:
        return str(type_graph.get("name"))
    if kind in {"list", "optional"}:
        return f"{kind}<{type_name(type_graph['of'])}>"
    return "unknown"
