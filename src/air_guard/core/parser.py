"""Parser for compact AIR contracts."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from air_guard.core.ast_nodes import (
    AirDocument,
    ConstraintDecl,
    EffectDecl,
    EnumDecl,
    ExampleAssignment,
    ExampleDecl,
    ExampleExpectation,
    FieldDecl,
    FunctionDecl,
    ModuleDecl,
    ParamDecl,
    RecordDecl,
    TypeRef,
)
from air_guard.core.diagnostics import Diagnostic, DiagnosticCollection, DiagnosticError
from air_guard.core.lexer import strip_line_comment
from air_guard.core.source_map import SourceLocation

IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
MODULE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*$")
FUNCTION_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\((.*)\)\s*->\s*(.+)$")
RECORD_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\((.*)\)$")


@dataclass(frozen=True)
class LogicalLine:
    text: str
    line: int
    column: int
    raw: str


def parse_file(path: str | Path) -> AirDocument:
    file_path = Path(path)
    return parse_source(file_path.read_text(), str(file_path))


def parse_source(source: str, file: str = "air/contracts.air") -> AirDocument:
    parser = _Parser(source, file)
    return parser.parse()


class _Parser:
    def __init__(self, source: str, file: str):
        self.source = source
        self.file = file
        self.lines = self._logical_lines(source)
        self.index = 0
        self.diagnostics = DiagnosticCollection()

    def parse(self) -> AirDocument:
        module: ModuleDecl | None = None
        declarations = []
        while self.index < len(self.lines):
            line = self.lines[self.index]
            text = line.text
            if text.startswith("module "):
                if module is not None:
                    self.error("AIR-PARSE-001", line, "Duplicate module declaration")
                name = text[len("module ") :].strip()
                if not MODULE_RE.match(name):
                    self.error("AIR-PARSE-001", line, f"Invalid module name: {name}")
                module = ModuleDecl(name, self.loc(line))
                self.index += 1
            elif self._looks_like_enum(text):
                declarations.append(self._parse_enum(line))
            elif self._looks_like_function(text):
                declarations.append(self._parse_function(line))
            elif self._looks_like_record_start(text):
                declarations.append(self._parse_record(line))
            else:
                self.error("AIR-PARSE-002", line, f"Unexpected token: {text}")
                self.index += 1
        if self.diagnostics.has_errors():
            raise DiagnosticError(self.diagnostics.diagnostics)
        return AirDocument(self.file, module, tuple(declarations), self.source)

    def _logical_lines(self, source: str) -> list[LogicalLine]:
        result: list[LogicalLine] = []
        for line_no, raw_line in enumerate(source.splitlines(), start=1):
            text = strip_line_comment(raw_line).rstrip()
            if not text.strip():
                continue
            column = len(text) - len(text.lstrip()) + 1
            result.append(LogicalLine(text.strip(), line_no, column, raw_line))
        return result

    def _looks_like_enum(self, text: str) -> bool:
        return "=" in text and "=>" not in text and "(" not in text.split("=", 1)[0]

    def _looks_like_function(self, text: str) -> bool:
        return bool(FUNCTION_RE.match(text))

    def _looks_like_record_start(self, text: str) -> bool:
        return bool(re.match(r"^[A-Za-z_][A-Za-z0-9_]*\(", text))

    def _parse_enum(self, line: LogicalLine) -> EnumDecl:
        left, right = line.text.split("=", 1)
        name = left.strip()
        if not IDENT_RE.match(name):
            self.error("AIR-PARSE-001", line, f"Invalid enum name: {name}")
        values = tuple(v.strip() for v in right.split("|") if v.strip())
        if not values or any(not IDENT_RE.match(value) for value in values):
            self.error("AIR-PARSE-001", line, f"Invalid enum values for {name}")
        self.index += 1
        return EnumDecl(name, values, self.loc(line))

    def _parse_record(self, start: LogicalLine) -> RecordDecl:
        text = start.text
        if text.endswith(")") and "(" in text:
            match = RECORD_RE.match(text)
            if not match:
                self.error("AIR-PARSE-001", start, f"Invalid record declaration: {text}")
                self.index += 1
                return RecordDecl("Invalid", (), self.loc(start))
            name, inner = match.groups()
            self.index += 1
            fields = self._parse_fields(inner, start)
            return RecordDecl(name, tuple(fields), self.loc(start))

        name = text[:-1].strip() if text.endswith("(") else text.split("(", 1)[0].strip()
        if not IDENT_RE.match(name):
            self.error("AIR-PARSE-001", start, f"Invalid record name: {name}")
        self.index += 1
        field_lines: list[LogicalLine] = []
        while self.index < len(self.lines):
            line = self.lines[self.index]
            if line.text == ")":
                self.index += 1
                fields = []
                for field_line in field_lines:
                    fields.extend(self._parse_fields(field_line.text.rstrip(","), field_line))
                return RecordDecl(name, tuple(fields), self.loc(start))
            field_lines.append(line)
            self.index += 1
        self.error("AIR-PARSE-001", start, f"Unclosed record declaration: {name}")
        return RecordDecl(name, (), self.loc(start))

    def _parse_function(self, start: LogicalLine) -> FunctionDecl:
        match = FUNCTION_RE.match(start.text)
        if not match:
            self.error("AIR-PARSE-001", start, f"Invalid function declaration: {start.text}")
            self.index += 1
            return FunctionDecl("invalid", (), TypeRef("string"), (), (), (), (), self.loc(start))
        name, params_text, return_text = match.groups()
        params = self._parse_params(params_text, start)
        return_type = parse_type(return_text.strip())
        self.index += 1
        effects: list[EffectDecl] = []
        requires: list[ConstraintDecl] = []
        ensures: list[ConstraintDecl] = []
        examples: list[ExampleDecl] = []

        while self.index < len(self.lines):
            line = self.lines[self.index]
            if line.column <= start.column and self._starts_declaration(line.text):
                break
            text = line.text
            if text == "pure":
                effects.append(EffectDecl("pure", None, self.loc(line)))
                self.index += 1
            elif text.startswith(("reads:", "writes:", "calls:")):
                kind, target = text.split(":", 1)
                effects.append(EffectDecl(kind, target.strip(), self.loc(line)))
                self.index += 1
            elif text.startswith("requires "):
                requires.append(ConstraintDecl(text[len("requires ") :].strip(), self.loc(line)))
                self.index += 1
            elif text.startswith("ensures "):
                ensures.append(ConstraintDecl(text[len("ensures ") :].strip(), self.loc(line)))
                self.index += 1
            elif text.startswith("example ") and text.endswith(":"):
                examples.append(self._parse_example(line))
            else:
                self.error("AIR-PARSE-002", line, f"Unexpected function body line: {text}")
                self.index += 1

        return FunctionDecl(name, tuple(params), return_type, tuple(effects), tuple(requires), tuple(ensures), tuple(examples), self.loc(start))

    def _parse_example(self, start: LogicalLine) -> ExampleDecl:
        name = start.text[len("example ") : -1].strip()
        if not name:
            self.error("AIR-PARSE-003", start, "Example name is required")
            name = "example"
        self.index += 1
        assignments: list[ExampleAssignment] = []
        expectations: list[ExampleExpectation] = []
        while self.index < len(self.lines):
            line = self.lines[self.index]
            if line.column <= start.column:
                break
            text = line.text
            is_expectation = text.startswith("=>")
            payload = text[2:].strip() if is_expectation else text
            if "=" not in payload:
                self.error("AIR-PARSE-003", line, f"Invalid example assignment: {text}")
                self.index += 1
                continue
            path, value = payload.split("=", 1)
            path = path.strip()
            value = value.strip()
            if not path or not value:
                self.error("AIR-PARSE-003", line, f"Invalid example assignment: {text}")
            if is_expectation:
                expectations.append(ExampleExpectation(path, value, self.loc(line)))
            else:
                assignments.append(ExampleAssignment(path, value, self.loc(line)))
            self.index += 1
        return ExampleDecl(name, tuple(assignments), tuple(expectations), self.loc(start))

    def _starts_declaration(self, text: str) -> bool:
        return text.startswith("module ") or self._looks_like_enum(text) or self._looks_like_function(text) or self._looks_like_record_start(text)

    def _parse_fields(self, text: str, line: LogicalLine) -> list[FieldDecl]:
        fields = []
        for part in split_top_level_commas(text):
            part = part.strip().rstrip(",")
            if not part:
                continue
            if ":" not in part:
                self.error("AIR-PARSE-001", line, f"Invalid field declaration: {part}")
                continue
            name, rest = part.split(":", 1)
            name = name.strip()
            if not IDENT_RE.match(name):
                self.error("AIR-PARSE-001", line, f"Invalid field name: {name}")
            type_text, constraint_text = split_type_and_constraint(rest.strip())
            constraints = ()
            if constraint_text:
                constraints = (ConstraintDecl(f"value {constraint_text}", self.loc(line)),)
            fields.append(FieldDecl(name, parse_type(type_text), constraints, self.loc(line)))
        return fields

    def _parse_params(self, text: str, line: LogicalLine) -> tuple[ParamDecl, ...]:
        params = []
        if not text.strip():
            return ()
        for part in split_top_level_commas(text):
            pieces = part.strip().split()
            if len(pieces) != 2:
                self.error("AIR-PARSE-001", line, f"Invalid function parameter: {part}")
                continue
            type_text, name = pieces
            if not IDENT_RE.match(name):
                self.error("AIR-PARSE-001", line, f"Invalid parameter name: {name}")
            params.append(ParamDecl(name, parse_type(type_text), self.loc(line)))
        return tuple(params)

    def loc(self, line: LogicalLine) -> SourceLocation:
        return SourceLocation(self.file, line.line, line.column)

    def error(self, code: str, line: LogicalLine, message: str) -> None:
        self.diagnostics.add(code, "error", self.file, line.line, line.column, message)


def split_top_level_commas(text: str) -> list[str]:
    parts: list[str] = []
    depth = 0
    in_string = False
    escape = False
    start = 0
    for index, char in enumerate(text):
        if escape:
            escape = False
            continue
        if char == "\\" and in_string:
            escape = True
            continue
        if char == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if char in "(<[":
            depth += 1
        elif char in ")>]":
            depth -= 1
        elif char == "," and depth == 0:
            parts.append(text[start:index])
            start = index + 1
    parts.append(text[start:])
    return parts


def split_type_and_constraint(text: str) -> tuple[str, str]:
    depth = 0
    for index, char in enumerate(text):
        if char == "<":
            depth += 1
        elif char == ">":
            if depth > 0:
                depth -= 1
            elif index + 1 < len(text) and text[index + 1] == "=":
                return text[:index].strip(), text[index:].strip()
        elif depth == 0 and text[index : index + 2] in {">=", "<=", "==", "!="}:
            return text[:index].strip(), text[index:].strip()
        elif depth == 0 and char in {">", "<"}:
            return text[:index].strip(), text[index:].strip()
    return text.strip(), ""


def parse_type(text: str) -> TypeRef:
    text = text.strip()
    match = re.match(r"^(list|optional)<(.+)>$", text)
    if match:
        name, inner = match.groups()
        return TypeRef(name, (parse_type(inner.strip()),))
    return TypeRef(text)
