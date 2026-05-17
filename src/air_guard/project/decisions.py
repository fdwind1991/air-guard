"""Human decision records for AIR Guard."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from air_guard.graph.duplicate_detector import normalized_pair


def default_decisions() -> dict[str, Any]:
    return {
        "business_decisions": [],
        "breaking_change_approvals": [],
        "accepted_similar_contracts": [],
        "rejected_candidates": [],
    }


def load_decisions(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    if not file_path.exists():
        return default_decisions()
    data = json.loads(file_path.read_text())
    return {**default_decisions(), **data}


def write_decisions(path: str | Path, decisions: dict[str, Any]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(decisions, sort_keys=True, indent=2) + "\n")


def accepted_similar_pairs(decisions: dict[str, Any]) -> set[tuple[str, str]]:
    pairs = set()
    for item in decisions.get("accepted_similar_contracts", []):
        contracts = item.get("contracts") or item.get("related_contracts") or []
        if len(contracts) == 2 and item.get("status", "accepted") == "accepted":
            pairs.add(normalized_pair(contracts[0], contracts[1]))
    return pairs


def has_breaking_approval(decisions: dict[str, Any], contract_id: str) -> bool:
    return any(
        item.get("status") == "accepted" and contract_id in item.get("related_contracts", [])
        for item in decisions.get("breaking_change_approvals", [])
    )


def has_business_decision(decisions: dict[str, Any], contract_id: str) -> bool:
    return any(
        item.get("status") == "accepted" and contract_id in item.get("related_contracts", [])
        for item in decisions.get("business_decisions", [])
    )


def decision_templates() -> dict[str, Any]:
    return {
        "new_business_rule": {
            "id": "DEC-0001",
            "status": "accepted",
            "summary": "Describe the approved business rule.",
            "related_contracts": ["business.v1.contract_id"],
            "reason": "Approved by the responsible human.",
        },
        "breaking_change_approval": {
            "id": "BREAK-0001",
            "status": "accepted",
            "summary": "Describe why the breaking change is intentional.",
            "related_contracts": ["business.v1.contract_id"],
            "reason": "Migration or rollout plan reference.",
        },
        "accepted_similar_contracts": {
            "id": "SIM-0001",
            "status": "accepted",
            "contracts": ["business.v1.First", "business.v1.Second"],
            "reason": "These contracts are intentionally distinct.",
        },
        "rejected_candidate": {
            "id": "CAND-0001",
            "status": "rejected",
            "reason": "The scanned code is not business logic.",
        },
        "accepted_candidate_needing_semantic_confirmation": {
            "id": "DEC-0002",
            "status": "pending",
            "summary": "Candidate skeleton needs complete business semantics.",
            "related_contracts": ["business.v1.candidate_contract"],
            "reason": "AIR cannot infer missing thresholds, states, effects, or examples.",
        },
    }
