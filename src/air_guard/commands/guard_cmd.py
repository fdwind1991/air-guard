"""air guard command."""

from __future__ import annotations

from air_guard.commands.common import load_project_config
from air_guard.commands.generate_cmd import check_generated_files
from air_guard.governance.guard import run_guard


def run(args) -> int:
    try:
        config = load_project_config(args)
    except FileNotFoundError as exc:
        print(f"AIR-CONFIG-001 error {exc}")
        return 1
    report = run_guard(config, check_generated=check_generated_files)
    print(report.as_text(), end="")
    return 0 if report.status in {"PASS", "WARN"} else 1
