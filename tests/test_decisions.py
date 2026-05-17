from air_guard.project.decisions import accepted_similar_pairs, decision_templates, default_decisions, has_business_decision


def test_decisions_helpers():
    decisions = default_decisions()
    decisions["business_decisions"].append({"status": "accepted", "related_contracts": ["business.v1.f"]})
    decisions["accepted_similar_contracts"].append({"status": "accepted", "contracts": ["b.B", "a.A"]})
    assert has_business_decision(decisions, "business.v1.f")
    assert ("a.A", "b.B") in accepted_similar_pairs(decisions)
    assert "new_business_rule" in decision_templates()
