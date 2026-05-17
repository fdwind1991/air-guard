from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from air_guard.commands.init_cmd import COMPACT_EXAMPLE
from air_guard.core.checker import check_document
from air_guard.core.parser import parse_source
from air_guard.graph.contract_graph import build_contract_graph


def sample_source() -> str:
    return COMPACT_EXAMPLE


def sample_graph():
    document = parse_source(sample_source(), "air/contracts.air")
    check = check_document(document)
    assert check.ok, check.diagnostics
    return build_contract_graph(document)


def run_air(args: list[str], cwd: Path):
    env = os.environ.copy()
    src = str(Path(__file__).resolve().parents[1] / "src")
    env["PYTHONPATH"] = src + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return subprocess.run(
        [sys.executable, "-m", "air_guard.cli", *args],
        cwd=cwd,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


def init_project(tmp_path: Path, cwd: Path) -> Path:
    project = tmp_path / "project"
    result = run_air(["init", "--compact", "--target", "typescript,react,python,php,sql,swift,json-schema", "--path", str(project)], cwd)
    assert result.returncode == 0, result.stderr + result.stdout
    return project


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")
