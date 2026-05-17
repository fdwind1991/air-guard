from __future__ import annotations

from pathlib import Path

from tests.helpers import run_air


def test_fresh_project_cli_smoke_and_generated_failure(tmp_path):
    project = tmp_path / "fresh"
    commands = [
        ["init", "--compact", "--target", "typescript,react,python,php,sql,swift,json-schema", "--path", str(project)],
        ["check", "--project", str(project)],
        ["graph", "--project", str(project)],
        ["duplicates", "--project", str(project)],
        ["generate", "--project", str(project)],
        ["generate", "--project", str(project), "--check"],
        ["guard", "--project", str(project)],
        ["verify", "--project", str(project)],
    ]
    for command in commands:
        result = run_air(command, Path.cwd())
        assert result.returncode == 0, command + [result.stdout, result.stderr]

    generated = project / "src" / "generated" / "air_ts" / "contracts.ts"
    generated.write_text(generated.read_text() + "// manual edit\n")
    failed = run_air(["generate", "--project", str(project), "--check"], Path.cwd())
    assert failed.returncode == 1
    assert "AIR-DRIFT-003" in failed.stdout
