"""air verify command."""

from __future__ import annotations

import subprocess
import sys

from air_guard.commands import duplicates_cmd, generate_cmd
from air_guard.commands.common import load_checked_graph, load_project_config, parser_error_code, print_and_code
from air_guard.core.diagnostics import Diagnostic, DiagnosticError


def run(args) -> int:
    try:
        config = load_project_config(args)
        _, graph, diagnostics = load_checked_graph(config)
        if any(d.severity == "error" for d in diagnostics):
            return print_and_code(diagnostics)
        drift = generate_cmd.check_generated_files(config, graph)
        if drift:
            return print_and_code(drift)
        test_dir = config.targets.get("python").tests if config.targets.get("python") else None
        if test_dir and (config.root / test_dir).exists():
            result = subprocess.run([sys.executable, "-m", "pytest", test_dir], cwd=config.root, check=False)
            if result.returncode != 0:
                print("AIR verify failed generated Python tests")
                return result.returncode
        print("AIR verify passed")
        return 0
    except DiagnosticError as exc:
        return parser_error_code(exc)
    except FileNotFoundError as exc:
        print(f"AIR-CONFIG-001 error {exc}")
        return 1
