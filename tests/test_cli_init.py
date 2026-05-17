from pathlib import Path

from tests.helpers import run_air


def test_cli_init_empty_and_no_overwrite(tmp_path):
    project = tmp_path / "app"
    result = run_air(["init", "--empty", "--path", str(project)], Path.cwd())
    assert result.returncode == 0, result.stderr + result.stdout
    assert (project / "air" / "air.toml").exists()
    assert (project / "air" / "contracts.air").read_text().startswith("# AIR compact")
    second = run_air(["init", "--empty", "--path", str(project)], Path.cwd())
    assert second.returncode == 1


def test_cli_init_compact_creates_expected_files(tmp_path):
    project = tmp_path / "app"
    result = run_air(["init", "--compact", "--path", str(project), "--target", "typescript,json-schema"], Path.cwd())
    assert result.returncode == 0
    assert "calculate_discount" in (project / "air" / "contracts.air").read_text()
    assert (project / "AGENTS.md").exists()
