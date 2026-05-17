from pathlib import Path

from tests.helpers import init_project, run_air


def test_cli_duplicates_works(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    result = run_air(["duplicates", "--project", str(project)], Path.cwd())
    assert result.returncode == 0
    assert "No duplicate" in result.stdout
