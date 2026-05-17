from pathlib import Path

from tests.helpers import init_project, run_air


def test_cli_verify_works(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    assert run_air(["generate", "--project", str(project)], Path.cwd()).returncode == 0
    result = run_air(["verify", "--project", str(project)], Path.cwd())
    assert result.returncode == 0, result.stderr + result.stdout
    assert "AIR verify passed" in result.stdout
