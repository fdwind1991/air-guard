from air_guard.governance.agent_policy import validate_agent_policy, write_agent_policy


def test_agent_policy_generated_and_validated(tmp_path):
    diagnostics = validate_agent_policy(tmp_path)
    assert diagnostics[0].code == "AIR-AGENT-001"
    write_agent_policy(tmp_path)
    assert validate_agent_policy(tmp_path) == []
    (tmp_path / "AGENTS.md").write_text("old")
    assert validate_agent_policy(tmp_path)[0].code == "AIR-AGENT-002"
