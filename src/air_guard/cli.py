"""AIR Guard command line interface."""

from __future__ import annotations

import argparse
import sys

from air_guard.commands import (
    agent_init_cmd,
    candidates_cmd,
    check_cmd,
    decision_template_cmd,
    diff_cmd,
    doctor_cmd,
    duplicates_cmd,
    explain_cmd,
    generate_cmd,
    graph_cmd,
    guard_cmd,
    init_cmd,
    scan_cmd,
    verify_cmd,
)
from air_guard.commands.accept_candidate_cmd import run_accept, run_reject


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="air", description="AIR Guard deterministic contract governance")
    parser.add_argument("--project", default=".", help="Project root containing air/air.toml")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init")
    _add_project(init)
    init.add_argument("--compact", action="store_true", help="Create compact generic example")
    init.add_argument("--empty", action="store_true", help="Create empty contracts file")
    init.add_argument("--target", help="Comma-separated targets")
    init.add_argument("--path", default=".")
    init.add_argument("--force", action="store_true")
    init.set_defaults(func=init_cmd.run)

    check = sub.add_parser("check")
    _add_project(check)
    check.add_argument("contract_file", nargs="?")
    check.set_defaults(func=check_cmd.run)

    graph = sub.add_parser("graph")
    _add_project(graph)
    graph.add_argument("--out")
    graph.set_defaults(func=graph_cmd.run)

    duplicates = sub.add_parser("duplicates")
    _add_project(duplicates)
    duplicates.add_argument("--threshold", type=float)
    duplicates.add_argument("--fail-on-similar", action="store_true")
    duplicates.set_defaults(func=duplicates_cmd.run)

    diff = sub.add_parser("diff")
    _add_project(diff)
    diff.add_argument("old_graph")
    diff.add_argument("new_graph")
    diff.set_defaults(func=diff_cmd.run)

    scan = sub.add_parser("scan")
    _add_project(scan)
    scan.set_defaults(func=scan_cmd.run)

    candidates = sub.add_parser("candidates")
    _add_project(candidates)
    candidates.add_argument("--json", action="store_true")
    candidates.set_defaults(func=candidates_cmd.run)

    accept = sub.add_parser("accept-candidate")
    _add_project(accept)
    accept.add_argument("candidate_id")
    accept.set_defaults(func=run_accept)

    reject = sub.add_parser("reject-candidate")
    _add_project(reject)
    reject.add_argument("candidate_id")
    reject.add_argument("--reason")
    reject.set_defaults(func=run_reject)

    generate = sub.add_parser("generate")
    _add_project(generate)
    generate.add_argument("--target")
    generate.add_argument("--check", action="store_true")
    generate.set_defaults(func=generate_cmd.run)

    verify = sub.add_parser("verify")
    _add_project(verify)
    verify.set_defaults(func=verify_cmd.run)

    guard = sub.add_parser("guard")
    _add_project(guard)
    guard.set_defaults(func=guard_cmd.run)

    doctor = sub.add_parser("doctor")
    _add_project(doctor)
    doctor.set_defaults(func=doctor_cmd.run)

    explain = sub.add_parser("explain")
    _add_project(explain)
    explain.add_argument("--format", choices=("markdown", "json"), default="markdown")
    explain.set_defaults(func=explain_cmd.run)

    agent_init = sub.add_parser("agent-init")
    _add_project(agent_init)
    agent_init.add_argument("--force", action="store_true")
    agent_init.set_defaults(func=agent_init_cmd.run)

    decision_template = sub.add_parser("decision-template")
    _add_project(decision_template)
    decision_template.set_defaults(func=decision_template_cmd.run)
    return parser


def _add_project(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--project", default=".", help=argparse.SUPPRESS)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "compact", False) and getattr(args, "empty", False):
        parser.error("--compact and --empty are mutually exclusive")
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
