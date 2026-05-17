"""Shared command helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from air_guard.core.checker import check_document
from air_guard.core.diagnostics import Diagnostic, DiagnosticError, print_diagnostics
from air_guard.core.parser import parse_file
from air_guard.graph.contract_graph import build_contract_graph
from air_guard.project.config import AirConfig, load_config


def load_project_config(args: Any) -> AirConfig:
    return load_config(getattr(args, "project", ".") or ".")


def load_checked_graph(config: AirConfig) -> tuple[Any, dict[str, Any], list[Diagnostic]]:
    document = parse_file(config.contract_path())
    check = check_document(document)
    if not check.ok:
        return document, {}, check.diagnostics
    return document, build_contract_graph(document), check.diagnostics


def checked_graph_from_file(path: str | Path) -> tuple[Any, dict[str, Any], list[Diagnostic]]:
    document = parse_file(path)
    check = check_document(document)
    if not check.ok:
        return document, {}, check.diagnostics
    return document, build_contract_graph(document), check.diagnostics


def print_and_code(diagnostics: list[Diagnostic]) -> int:
    print_diagnostics(diagnostics)
    return 1 if any(d.severity == "error" for d in diagnostics) else 0


def parser_error_code(exc: DiagnosticError) -> int:
    print_diagnostics(exc.diagnostics)
    return 1
