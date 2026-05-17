"""Canonical contract graph construction."""

from __future__ import annotations

import json
from typing import Any

from air_guard.core.ast_nodes import AirDocument, EnumDecl, FunctionDecl, RecordDecl
from air_guard.core.checker import PRIMITIVES
from air_guard.core.constraints import normalize_constraint
from air_guard.core.graph_ir import type_to_graph
from air_guard.core.hashing import hash_json, sha256_text, stable_json
from air_guard.version import AIR_VERSION, GRAPH_SCHEMA_VERSION


def build_contract_graph(document: AirDocument) -> dict[str, Any]:
    module = document.module_name()
    source_hash = sha256_text(document.source_text)
    contracts = []
    edges = []
    for declaration in document.declarations:
        if isinstance(declaration, EnumDecl):
            contract = {
                "contract_id": f"{module}.{declaration.name}",
                "kind": "enum",
                "module": module,
                "name": declaration.name,
                "values": sorted(declaration.values),
                "dependencies": [],
                "source": declaration.loc.as_dict(),
            }
        elif isinstance(declaration, RecordDecl):
            dependencies = sorted(
                {
                    _contract_dep(module, field.type_ref.name)
                    for field in declaration.fields
                    if field.type_ref.name not in PRIMITIVES and field.type_ref.name not in {"list", "optional"}
                }
            )
            contract = {
                "contract_id": f"{module}.{declaration.name}",
                "kind": "record",
                "module": module,
                "name": declaration.name,
                "fields": [
                    {
                        "name": field.name,
                        "type": type_to_graph(field.type_ref, PRIMITIVES),
                        "constraints": [normalize_constraint(c.expr) for c in field.constraints],
                    }
                    for field in sorted(declaration.fields, key=lambda f: f.name)
                ],
                "dependencies": dependencies,
                "source": declaration.loc.as_dict(),
            }
        elif isinstance(declaration, FunctionDecl):
            dependencies = {
                _contract_dep(module, param.type_ref.name)
                for param in declaration.params
                if param.type_ref.name not in PRIMITIVES and param.type_ref.name not in {"list", "optional"}
            }
            if declaration.return_type.name not in PRIMITIVES and declaration.return_type.name not in {"list", "optional"}:
                dependencies.add(_contract_dep(module, declaration.return_type.name))
            contract = {
                "contract_id": f"{module}.{declaration.name}",
                "kind": "function",
                "module": module,
                "name": declaration.name,
                "params": [
                    {"name": param.name, "type": type_to_graph(param.type_ref, PRIMITIVES)}
                    for param in declaration.params
                ],
                "return_type": type_to_graph(declaration.return_type, PRIMITIVES),
                "effects": sorted(effect.display() for effect in declaration.effects),
                "requires": [normalize_constraint(c.expr) for c in declaration.requires],
                "ensures": [normalize_constraint(c.expr) for c in declaration.ensures],
                "examples": [
                    {
                        "name": example.name,
                        "assignments": sorted(
                            [{"path": assignment.path, "value": assignment.value} for assignment in example.assignments],
                            key=lambda item: (item["path"], item["value"]),
                        ),
                        "expectations": sorted(
                            [{"path": expectation.path, "value": expectation.value} for expectation in example.expectations],
                            key=lambda item: (item["path"], item["value"]),
                        ),
                    }
                    for example in declaration.examples
                ],
                "dependencies": sorted(dependencies),
                "source": declaration.loc.as_dict(),
            }
        else:
            continue
        semantic = {key: value for key, value in contract.items() if key not in {"semantic_hash", "source"}}
        contract["semantic_hash"] = hash_json(semantic)
        contracts.append(contract)
        for dependency in contract["dependencies"]:
            edges.append({"from": contract["contract_id"], "to": dependency, "kind": "uses"})

    contracts = sorted(contracts, key=lambda contract: contract["contract_id"])
    edges = sorted(edges, key=lambda edge: (edge["from"], edge["to"], edge["kind"]))
    graph_hash_payload = {
        "graph_schema_version": GRAPH_SCHEMA_VERSION,
        "air_version": AIR_VERSION,
        "contracts": [_without_source(contract) for contract in contracts],
        "edges": edges,
    }
    graph = {
        "graph_schema_version": GRAPH_SCHEMA_VERSION,
        "air_version": AIR_VERSION,
        "contracts": contracts,
        "edges": edges,
        "source_hash": source_hash,
        "graph_hash": hash_json(graph_hash_payload),
    }
    return graph


def graph_to_json(graph: dict[str, Any]) -> str:
    return json.dumps(graph, sort_keys=True, indent=2) + "\n"


def contract_by_id(graph: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {contract["contract_id"]: contract for contract in graph.get("contracts", [])}


def semantic_shape(contract: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in contract.items()
        if key not in {"contract_id", "module", "name", "semantic_hash", "source"}
    }


def semantic_shape_text(contract: dict[str, Any]) -> str:
    return stable_json(semantic_shape(contract))


def _contract_dep(module: str, name: str) -> str:
    return f"{module}.{name}"


def _without_source(contract: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in contract.items() if key != "source"}
