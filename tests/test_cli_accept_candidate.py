from pathlib import Path

from tests.helpers import init_project, run_air


def test_cli_accept_and_reject_candidate_work(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    (project / "air" / "contract_candidates.json").write_text(
        '{"candidates":[{"id":"CAND-0001","status":"pending","file":"x","line":1,"reason":"r","suggested_contract_name":"calculate_rule","requires_user_decision":true}]}'
    )
    accepted = run_air(["accept-candidate", "--project", str(project), "CAND-0001"], Path.cwd())
    assert accepted.returncode == 0, accepted.stderr + accepted.stdout
    contracts = (project / "air" / "contracts.air").read_text()
    assert "calculate_rule" in contracts
    assert "# Candidate CAND-0001" in contracts
    assert 'input.value = "pending"' in contracts
    assert '"status": "accepted"' in (project / "air" / "contract_candidates.json").read_text()
    assert '"status": "pending"' in (project / "air" / "decisions.json").read_text()
    rejected = run_air(["reject-candidate", "--project", str(project), "CAND-0001", "--reason", "not logic"], Path.cwd())
    assert rejected.returncode == 0
