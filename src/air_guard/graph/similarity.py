"""Deterministic contract similarity scoring."""

from __future__ import annotations

from difflib import SequenceMatcher
from typing import Any

from air_guard.core.graph_ir import type_name


def normalized_name_similarity(left: str, right: str) -> float:
    return SequenceMatcher(None, _normalize(left), _normalize(right)).ratio()


def score_contract_similarity(left: dict[str, Any], right: dict[str, Any]) -> tuple[float, list[str]]:
    if left.get("kind") != right.get("kind"):
        return 0.0, ["different contract kinds"]
    kind = left.get("kind")
    name_score = normalized_name_similarity(str(left.get("name")), str(right.get("name")))
    reasons = []
    scores = [name_score * 0.2]
    if name_score >= 0.55:
        reasons.append(f"similar names: {left.get('name')} / {right.get('name')}")
    if kind == "record":
        left_fields = {field["name"]: type_name(field["type"]) for field in left.get("fields", [])}
        right_fields = {field["name"]: type_name(field["type"]) for field in right.get("fields", [])}
        field_overlap = _overlap(set(left_fields), set(right_fields))
        type_overlap = _overlap(set(left_fields.values()), set(right_fields.values()))
        scores.extend([field_overlap * 0.5, type_overlap * 0.3])
        if field_overlap:
            reasons.append(f"{len(set(left_fields) & set(right_fields))} field names overlap")
        if type_overlap:
            reasons.append("field types overlap")
    elif kind == "enum":
        value_overlap = _overlap(set(left.get("values", [])), set(right.get("values", [])))
        scores.append(value_overlap * 0.8)
        if value_overlap:
            reasons.append("enum values overlap")
    elif kind == "function":
        left_params = [type_name(param["type"]) for param in left.get("params", [])]
        right_params = [type_name(param["type"]) for param in right.get("params", [])]
        param_score = 1.0 if left_params == right_params else _overlap(set(left_params), set(right_params))
        return_score = 1.0 if type_name(left.get("return_type", {})) == type_name(right.get("return_type", {})) else 0.0
        effect_score = _overlap(set(left.get("effects", [])), set(right.get("effects", [])))
        constraint_score = _overlap(set(left.get("requires", []) + left.get("ensures", [])), set(right.get("requires", []) + right.get("ensures", [])))
        scores.extend([param_score * 0.3, return_score * 0.2, effect_score * 0.15, constraint_score * 0.15])
        if param_score:
            reasons.append("function parameter shapes overlap")
        if return_score:
            reasons.append("return types match")
        if effect_score:
            reasons.append("effects overlap")
        if constraint_score:
            reasons.append("constraints overlap")
    score = min(1.0, sum(scores))
    return round(score, 3), reasons or ["low deterministic similarity"]


def _normalize(name: str) -> str:
    return "".join(char.lower() for char in name if char.isalnum())


def _overlap(left: set[str], right: set[str]) -> float:
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)
