from pathlib import Path

from tests.helpers import init_project, run_air


def test_cli_candidates_works(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    (project / "air" / "contract_candidates.json").write_text('{"candidates":[{"id":"CAND-0001","status":"pending","file":"x","line":1,"reason":"r"}]}')
    result = run_air(["candidates", "--project", str(project)], Path.cwd())
    assert result.returncode == 0
    assert "CAND-0001 pending" in result.stdout
