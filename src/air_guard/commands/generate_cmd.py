"""air generate command."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from air_guard.commands.common import load_checked_graph, load_project_config, parser_error_code, print_and_code
from air_guard.core.diagnostics import Diagnostic, DiagnosticError
from air_guard.core.hashing import sha256_text
from air_guard.project.config import AirConfig, normalize_target_name, parse_target_list
from air_guard.project.lockfile import build_lockfile, load_lockfile, write_lockfile
from air_guard.targets.base import GeneratedFile
from air_guard.targets.json_schema.generator import JsonSchemaGenerator
from air_guard.targets.php.generator import PhpGenerator
from air_guard.targets.python.generator import PythonGenerator
from air_guard.targets.react.generator import ReactGenerator
from air_guard.targets.sql.generator import SqlGenerator
from air_guard.targets.swift.generator import SwiftGenerator
from air_guard.targets.typescript.generator import TypeScriptGenerator

GENERATORS = {
    "typescript": TypeScriptGenerator(),
    "react": ReactGenerator(),
    "python": PythonGenerator(),
    "php": PhpGenerator(),
    "sql": SqlGenerator(),
    "swift": SwiftGenerator(),
    "json_schema": JsonSchemaGenerator(),
}


def render_generated_files(config: AirConfig, graph: dict[str, Any], selected: list[str] | None = None) -> list[tuple[str, GeneratedFile]]:
    selected_set = set(selected or [name for name, target in config.targets.items() if target.enabled])
    files: list[tuple[str, GeneratedFile]] = []
    for name in sorted(selected_set):
        normalized = normalize_target_name(name)
        target = config.targets[normalized]
        generator = GENERATORS[normalized]
        for generated in generator.render(graph, target.out, target.tests):
            files.append((normalized, generated))
    return sorted(files, key=lambda item: item[1].path)


def check_generated_files(config: AirConfig, graph: dict[str, Any], selected: list[str] | None = None) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    expected = render_generated_files(config, graph, selected)
    lock = load_lockfile(config.lockfile_path())
    if lock is None:
        diagnostics.append(Diagnostic("AIR-LOCK-001", "error", str(config.lockfile_path().relative_to(config.root)), 1, 1, "AIR lockfile is missing"))
        lock = {}
    else:
        if lock.get("source_hash") != graph.get("source_hash"):
            diagnostics.append(Diagnostic("AIR-LOCK-001", "error", str(config.lockfile_path().relative_to(config.root)), 1, 1, "AIR lockfile source hash is stale"))
        if lock.get("graph_hash") != graph.get("graph_hash"):
            diagnostics.append(Diagnostic("AIR-LOCK-001", "error", str(config.lockfile_path().relative_to(config.root)), 1, 1, "AIR lockfile graph hash is stale"))
    locked_hashes = {
        file_item["path"]: file_item["hash"]
        for target in lock.get("targets", [])
        for file_item in target.get("files", [])
    }
    for _, generated in expected:
        path = config.root / generated.path
        if generated.path not in locked_hashes:
            diagnostics.append(Diagnostic("AIR-LOCK-001", "error", str(config.lockfile_path().relative_to(config.root)), 1, 1, f"AIR lockfile is missing generated file entry: {generated.path}"))
        if not path.exists():
            diagnostics.append(Diagnostic("AIR-DRIFT-002", "error", generated.path, 1, 1, "Generated file is missing"))
            continue
        actual = path.read_text()
        if actual != generated.content:
            actual_hash = sha256_text(actual)
            code = "AIR-DRIFT-003" if locked_hashes.get(generated.path) and locked_hashes.get(generated.path) != actual_hash else "AIR-DRIFT-001"
            diagnostics.append(Diagnostic(code, "error", generated.path, 1, 1, "Generated file is stale or manually modified"))
    return diagnostics


def write_generated_files(config: AirConfig, graph: dict[str, Any], selected: list[str] | None = None) -> None:
    generated = render_generated_files(config, graph, selected)
    targets: dict[str, dict[str, Any]] = {}
    for target_name, generated_file in generated:
        path = config.root / generated_file.path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(generated_file.content)
        target_entry = targets.setdefault(target_name, {"name": target_name, "out": config.targets[target_name].out, "files": []})
        target_entry["files"].append({"path": generated_file.path, "hash": sha256_text(generated_file.content)})
    lock = build_lockfile(config.contracts, graph["source_hash"], graph["graph_hash"], [targets[name] for name in sorted(targets)])
    write_lockfile(config.lockfile_path(), lock)


def run(args) -> int:
    try:
        config = load_project_config(args)
        selected = parse_target_list(args.target)
        _, graph, diagnostics = load_checked_graph(config)
        if any(d.severity == "error" for d in diagnostics):
            return print_and_code(diagnostics)
        if args.check:
            drift = check_generated_files(config, graph, selected)
            if not drift:
                print("Generated artifacts are up to date")
            return print_and_code(drift)
        write_generated_files(config, graph, selected)
        print("Generated AIR target artifacts")
        return 0
    except DiagnosticError as exc:
        return parser_error_code(exc)
    except FileNotFoundError as exc:
        print(f"AIR-CONFIG-001 error {exc}")
        return 1
