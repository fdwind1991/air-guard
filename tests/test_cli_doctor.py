from pathlib import Path

from tests.helpers import init_project, run_air


def test_cli_doctor_works(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    result = run_air(["doctor", "--project", str(project)], Path.cwd())
    assert result.returncode == 0
    assert "config: ok" in result.stdout
