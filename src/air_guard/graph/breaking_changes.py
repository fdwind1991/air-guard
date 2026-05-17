"""Conservative breaking-change detection for AIR graph JSON."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from air_guard.core.graph_ir import type_name
from air_guard.graph.contract_graph import contract_by_id


@dataclass(frozen=True)
class Change:
    category: str
    code: str
    contract_id: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {
            "category": self.category,
            "code": self.code,
            "contract_id": self.contract_id,
            "message": self.message,
        }


def detect_breaking_changes(old_graph: dict[str, Any], new_graph: dict[str, Any]) -> list[Change]:
    changes: list[Change] = []
    old = contract_by_id(old_graph)
    new = contract_by_id(new_graph)
    for contract_id in sorted(set(old) - set(new)):
        changes.append(Change("breaking", "AIR-BREAK-001", contract_id, "Contract was removed"))
    for contract_id in sorted(set(new) - set(old)):
        changes.append(Change("informational", "AIR-BREAK-INFO", contract_id, "Contract was added"))
    for contract_id in sorted(set(old) & set(new)):
        changes.extend(_compare_contract(old[contract_id], new[contract_id]))
    return changes


def _compare_contract(old: dict[str, Any], new: dict[str, Any]) -> list[Change]:
    contract_id = old["contract_id"]
    changes: list[Change] = []
    if old.get("kind") != new.get("kind"):
        return [Change("breaking", "AIR-BREAK-001", contract_id, "Contract kind changed")]
    kind = old.get("kind")
    if kind == "record":
        old_fields = {field["name"]: field for field in old.get("fields", [])}
        new_fields = {field["name"]: field for field in new.get("fields", [])}
        for field in sorted(set(old_fields) - set(new_fields)):
            changes.append(Change("breaking", "AIR-BREAK-001", contract_id, f"Field removed: {field}"))
        for field in sorted(set(old_fields) & set(new_fields)):
            if type_name(old_fields[field]["type"]) != type_name(new_fields[field]["type"]):
                changes.append(Change("breaking", "AIR-BREAK-001", contract_id, f"Field type changed: {field}"))
            if len(new_fields[field].get("constraints", [])) > len(old_fields[field].get("constraints", [])):
                changes.append(Change("potentially_breaking", "AIR-BREAK-001", contract_id, f"Field constraint tightened or added: {field}"))
            if len(new_fields[field].get("constraints", [])) < len(old_fields[field].get("constraints", [])):
                changes.append(Change("potentially_breaking", "AIR-BREAK-001", contract_id, f"Field constraint loosened or removed: {field}"))
    elif kind == "enum":
        old_values = set(old.get("values", []))
        new_values = set(new.get("values", []))
        for value in sorted(old_values - new_values):
            changes.append(Change("breaking", "AIR-BREAK-001", contract_id, f"Enum value removed: {value}"))
        for value in sorted(new_values - old_values):
            changes.append(Change("potentially_breaking", "AIR-BREAK-001", contract_id, f"Enum value added: {value}"))
    elif kind == "function":
        if _param_shape(old) != _param_shape(new):
            changes.append(Change("breaking", "AIR-BREAK-001", contract_id, "Function parameters changed"))
        if type_name(old.get("return_type", {})) != type_name(new.get("return_type", {})):
            changes.append(Change("breaking", "AIR-BREAK-001", contract_id, "Function return type changed"))
        if old.get("effects") != new.get("effects"):
            category = "breaking" if "pure" in old.get("effects", []) and "pure" not in new.get("effects", []) else "potentially_breaking"
            changes.append(Change(category, "AIR-BREAK-001", contract_id, "Function effects changed"))
        if old.get("requires") != new.get("requires"):
            changes.append(Change("potentially_breaking", "AIR-BREAK-001", contract_id, "Function requires changed"))
        if old.get("ensures") != new.get("ensures"):
            changes.append(Change("potentially_breaking", "AIR-BREAK-001", contract_id, "Function ensures changed"))
        if len(new.get("examples", [])) < len(old.get("examples", [])):
            changes.append(Change("potentially_breaking", "AIR-BREAK-001", contract_id, "Function example removed"))
    return changes


def _param_shape(contract: dict[str, Any]) -> list[tuple[str, str]]:
    return [(param["name"], type_name(param["type"])) for param in contract.get("params", [])]
