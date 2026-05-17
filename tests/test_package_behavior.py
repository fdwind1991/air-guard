from __future__ import annotations

import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import air_guard
from tests.helpers import run_air


def test_package_imports_cleanly_and_has_no_runtime_dependencies():
    assert air_guard.__version__ == "0.1.0"
    data = tomllib.loads(Path("pyproject.toml").read_text())
    assert data["project"]["dependencies"] == []


def test_python_module_help_and_console_entrypoint_help_work():
    module_help = run_air(["--help"], Path.cwd())
    assert module_help.returncode == 0
    assert "AIR Guard deterministic contract governance" in module_help.stdout
    air_bin = shutil.which("air")
    if air_bin:
        entrypoint = subprocess.run([air_bin, "--help"], text=True, capture_output=True, check=False)
        assert entrypoint.returncode == 0
        assert "AIR Guard deterministic contract governance" in entrypoint.stdout
