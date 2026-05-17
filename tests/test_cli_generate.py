from pathlib import Path

from tests.helpers import init_project, run_air


def test_cli_generate_and_check_detect_drift(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    generated = run_air(["generate", "--project", str(project)], Path.cwd())
    assert generated.returncode == 0, generated.stderr + generated.stdout
    checked = run_air(["generate", "--project", str(project), "--check"], Path.cwd())
    assert checked.returncode == 0, checked.stderr + checked.stdout
    path = project / "src" / "generated" / "air_ts" / "contracts.ts"
    path.write_text(path.read_text() + "// manual edit\n")
    drift = run_air(["generate", "--project", str(project), "--check"], Path.cwd())
    assert drift.returncode == 1
    assert "AIR-DRIFT-003" in drift.stdout
