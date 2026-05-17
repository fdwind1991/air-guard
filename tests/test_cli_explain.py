from pathlib import Path

from tests.helpers import init_project, run_air


def test_cli_explain_works(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    result = run_air(["explain", "--project", str(project), "--format", "json"], Path.cwd())
    assert result.returncode == 0
    assert "business.v1.calculate_discount" in result.stdout
