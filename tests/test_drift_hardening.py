from __future__ import annotations

from pathlib import Path

from tests.helpers import init_project, run_air


def test_generate_check_detects_python_drift_missing_file_contract_change_and_stale_lock(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    assert run_air(["generate", "--project", str(project)], Path.cwd()).returncode == 0
    assert run_air(["generate", "--project", str(project), "--check"], Path.cwd()).returncode == 0

    python_file = project / "src" / "generated" / "air_py" / "contracts.py"
    python_file.write_text(python_file.read_text() + "# manual edit\n")
    python_drift = run_air(["generate", "--project", str(project), "--check"], Path.cwd())
    assert python_drift.returncode == 1
    assert "AIR-DRIFT-003" in python_drift.stdout

    assert run_air(["generate", "--project", str(project)], Path.cwd()).returncode == 0
    swift_file = project / "ios" / "generated" / "air" / "Contracts.swift"
    swift_file.unlink()
    missing = run_air(["generate", "--project", str(project), "--check"], Path.cwd())
    assert missing.returncode == 1
    assert "AIR-DRIFT-002" in missing.stdout

    assert run_air(["generate", "--project", str(project)], Path.cwd()).returncode == 0
    contracts = project / "air" / "contracts.air"
    contracts.write_text(contracts.read_text().replace("blocked", "blocked | review"))
    stale = run_air(["generate", "--project", str(project), "--check"], Path.cwd())
    assert stale.returncode == 1
    assert "AIR-LOCK-001" in stale.stdout
    assert "AIR-DRIFT-001" in stale.stdout


def test_generate_check_detects_stale_air_lock_even_when_files_match(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    assert run_air(["generate", "--project", str(project)], Path.cwd()).returncode == 0
    lock = project / "air" / "air.lock"
    lock.write_text(lock.read_text().replace('"graph_hash": "sha256:', '"graph_hash": "sha256:stale'))
    result = run_air(["generate", "--project", str(project), "--check"], Path.cwd())
    assert result.returncode == 1
    assert "AIR-LOCK-001" in result.stdout
