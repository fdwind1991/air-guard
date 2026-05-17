from air_guard.governance.assumption_gate import pending_candidate_diagnostics, similar_contract_gate
from air_guard.graph.duplicate_detector import DuplicateFinding


def test_pending_candidate_requires_decision():
    diagnostics = pending_candidate_diagnostics({"candidates": [{"id": "CAND-0001", "status": "pending", "requires_user_decision": True, "reason": "x"}]})
    assert diagnostics[0].code == "AIR-AGENT-005"


def test_similar_contract_gate_requires_decision_when_blocking():
    diagnostics = similar_contract_gate([DuplicateFinding("similar", "a.A", "a.B", 0.9, ("similar",), False)], True)
    assert diagnostics[0].code == "AIR-AGENT-007"
