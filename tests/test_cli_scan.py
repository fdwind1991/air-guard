from pathlib import Path

from tests.helpers import init_project, run_air


def test_cli_scan_works(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    before = (project / "air" / "contracts.air").read_text()
    (project / "src").mkdir(exist_ok=True)
    (project / "src" / "rules.py").write_text("def calculate_rule():\n    return 1\n")
    result = run_air(["scan", "--project", str(project)], Path.cwd())
    assert result.returncode == 1
    assert "AIR-AGENT-003" in result.stdout
    assert "CAND-0001" in (project / "air" / "contract_candidates.json").read_text()
    assert (project / "air" / "contracts.air").read_text() == before


def test_cli_scan_candidate_ids_are_deterministic(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    src = project / "src"
    src.mkdir(exist_ok=True)
    (src / "a_rules.py").write_text("def calculate_rule():\n    return 1\n")
    (src / "b_policy.py").write_text("def approve_policy():\n    return True\n")
    first = run_air(["scan", "--project", str(project)], Path.cwd())
    second = run_air(["scan", "--project", str(project)], Path.cwd())
    assert first.returncode == 1
    assert second.returncode == 1
    data = (project / "air" / "contract_candidates.json").read_text()
    assert data.count("CAND-0001") == 1
    assert data.count("CAND-0002") == 1
