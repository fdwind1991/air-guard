"""Semantic checker for AIR compact contracts."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from air_guard.core.ast_nodes import (
    AirDocument,
    ConstraintDecl,
    EnumDecl,
    FieldDecl,
    FunctionDecl,
    RecordDecl,
    TypeRef,
)
from air_guard.core.constraints import ConstraintError, validate_constraint
from air_guard.core.diagnostics import Diagnostic, DiagnosticCollection

PRIMITIVES = {"string", "int", "decimal", "bool", "uuid", "email", "date", "datetime", "money"}
COMPOSITES = {"list", "optional"}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


@dataclass
class CheckResult:
    document: AirDocument
    diagnostics: list[Diagnostic]

    @property
    def ok(self) -> bool:
        return not any(d.severity == "error" for d in self.diagnostics)


def check_document(document: AirDocument) -> CheckResult:
    checker = _Checker(document)
    return checker.check()


class _Checker:
    def __init__(self, document: AirDocument):
        self.document = document
        self.diagnostics = DiagnosticCollection()
        self.records: dict[str, RecordDecl] = {}
        self.enums: dict[str, EnumDecl] = {}
        self.functions: dict[str, FunctionDecl] = {}

    def check(self) -> CheckResult:
        if self.document.module is None:
            self.diagnostics.add("AIR-MOD-001", "error", self.document.file, 1, 1, "Missing module declaration")
        self._index_declarations()
        for enum in self.enums.values():
            self._check_enum(enum)
        for record in self.records.values():
            self._check_record(record)
        for function in self.functions.values():
            self._check_function(function)
        return CheckResult(self.document, self.diagnostics.sorted())

    def _index_declarations(self) -> None:
        type_names: set[str] = set()
        for declaration in self.document.declarations:
            if isinstance(declaration, EnumDecl):
                if declaration.name in type_names or declaration.name in PRIMITIVES:
                    self.error("AIR-TYPE-002", declaration, f"Duplicate type: {declaration.name}")
                type_names.add(declaration.name)
                self.enums[declaration.name] = declaration
            elif isinstance(declaration, RecordDecl):
                if declaration.name in type_names or declaration.name in PRIMITIVES:
                    self.error("AIR-TYPE-002", declaration, f"Duplicate type: {declaration.name}")
                type_names.add(declaration.name)
                self.records[declaration.name] = declaration
            elif isinstance(declaration, FunctionDecl):
                if declaration.name in self.functions:
                    self.error("AIR-FN-001", declaration, f"Duplicate function: {declaration.name}")
                self.functions[declaration.name] = declaration

    def _check_enum(self, enum: EnumDecl) -> None:
        if len(set(enum.values)) != len(enum.values):
            self.error("AIR-TYPE-002", enum, f"Duplicate enum value in {enum.name}")

    def _check_record(self, record: RecordDecl) -> None:
        names: set[str] = set()
        for field in record.fields:
            if field.name in names:
                self.diagnostics.add("AIR-TYPE-002", "error", field.loc.file, field.loc.line, field.loc.column, f"Duplicate field: {field.name}")
            names.add(field.name)
            self._check_type(field.type_ref, field.loc.file, field.loc.line, field.loc.column)
            for constraint in field.constraints:
                self._check_constraint(constraint, {"value"})

    def _check_function(self, function: FunctionDecl) -> None:
        param_names = {param.name for param in function.params}
        for param in function.params:
            self._check_type(param.type_ref, param.loc.file, param.loc.line, param.loc.column)
        self._check_type(function.return_type, function.loc.file, function.loc.line, function.loc.column)
        if not function.effects:
            self.error("AIR-EFFECT-001", function, f"Function {function.name} is missing effects")
        if any(effect.kind == "pure" for effect in function.effects) and len(function.effects) > 1:
            self.error("AIR-EFFECT-002", function, "pure cannot be combined with reads/writes/calls")
        if not function.ensures:
            self.error("AIR-CONTRACT-002", function, f"Function {function.name} is missing ensures")
        if not function.examples:
            self.error("AIR-EXAMPLE-001", function, f"Function {function.name} is missing example")
        context_paths = self._function_context_paths(function)
        for constraint in function.requires:
            self._check_constraint(constraint, context_paths, "AIR-CONTRACT-001")
        for constraint in function.ensures:
            self._check_constraint(constraint, context_paths, "AIR-CONTRACT-003")
        for example in function.examples:
            for assignment in example.assignments:
                if not self._example_input_path_valid(function, assignment.path):
                    self.diagnostics.add("AIR-EXAMPLE-002", "error", assignment.loc.file, assignment.loc.line, assignment.loc.column, f"Invalid example input: {assignment.path}")
                    continue
                expected_type = self._type_for_example_path(function, assignment.path)
                if expected_type and not self._value_compatible(expected_type, assignment.value):
                    self.diagnostics.add("AIR-EXAMPLE-002", "error", assignment.loc.file, assignment.loc.line, assignment.loc.column, f"Example value is not compatible with {expected_type.display()}: {assignment.value}")
            for expectation in example.expectations:
                if not self._example_expectation_path_valid(function, expectation.path):
                    self.diagnostics.add("AIR-EXAMPLE-003", "error", expectation.loc.file, expectation.loc.line, expectation.loc.column, f"Invalid example expectation: {expectation.path}")
                    continue
                expected_type = self._type_for_expectation_path(function, expectation.path)
                if expected_type and not self._value_compatible(expected_type, expectation.value):
                    self.diagnostics.add("AIR-EXAMPLE-003", "error", expectation.loc.file, expectation.loc.line, expectation.loc.column, f"Example expectation is not compatible with {expected_type.display()}: {expectation.value}")
            if not example.expectations:
                self.diagnostics.add("AIR-EXAMPLE-003", "error", example.loc.file, example.loc.line, example.loc.column, f"Example {example.name} is missing expectation")
        if len(param_names) != len(function.params):
            self.error("AIR-FN-001", function, f"Duplicate parameter in function {function.name}")

    def _check_type(self, type_ref: TypeRef, file: str, line: int, column: int) -> None:
        if type_ref.name in COMPOSITES:
            if len(type_ref.args) != 1:
                self.diagnostics.add("AIR-TYPE-001", "error", file, line, column, f"Invalid composite type: {type_ref.display()}")
            for arg in type_ref.args:
                self._check_type(arg, file, line, column)
            return
        if type_ref.name not in PRIMITIVES and type_ref.name not in self.records and type_ref.name not in self.enums:
            self.diagnostics.add("AIR-TYPE-001", "error", file, line, column, f"Unknown type: {type_ref.name}")

    def _check_constraint(self, constraint: ConstraintDecl, paths: set[str], code: str = "AIR-CONTRACT-001") -> None:
        try:
            validate_constraint(constraint.expr, paths)
        except ConstraintError as exc:
            self.diagnostics.add(code, "error", constraint.loc.file, constraint.loc.line, constraint.loc.column, f"Invalid constraint: {exc}")

    def _function_context_paths(self, function: FunctionDecl) -> set[str]:
        paths = set()
        for param in function.params:
            paths.add(param.name)
            paths.update(f"{param.name}.{field.name}" for field in self._fields_for_type(param.type_ref))
        paths.add("result")
        paths.update(f"result.{field.name}" for field in self._fields_for_type(function.return_type))
        return paths

    def _fields_for_type(self, type_ref: TypeRef) -> tuple[FieldDecl, ...]:
        if type_ref.name in self.records:
            return self.records[type_ref.name].fields
        return ()

    def _example_input_path_valid(self, function: FunctionDecl, path: str) -> bool:
        return self._type_for_example_path(function, path) is not None

    def _example_expectation_path_valid(self, function: FunctionDecl, path: str) -> bool:
        return self._type_for_expectation_path(function, path) is not None

    def _type_for_example_path(self, function: FunctionDecl, path: str) -> TypeRef | None:
        root, _, rest = path.partition(".")
        param = next((param for param in function.params if param.name == root), None)
        if param is None:
            return None
        return self._type_for_path(param.type_ref, rest) if rest else param.type_ref

    def _type_for_expectation_path(self, function: FunctionDecl, path: str) -> TypeRef | None:
        if path == "result":
            return function.return_type
        if path.startswith("result."):
            return self._type_for_path(function.return_type, path[len("result.") :])
        return self._type_for_path(function.return_type, path)

    def _type_for_path(self, type_ref: TypeRef, path: str) -> TypeRef | None:
        if not path:
            return type_ref
        if type_ref.name not in self.records:
            return None
        first, _, rest = path.partition(".")
        field = next((field for field in self.records[type_ref.name].fields if field.name == first), None)
        if field is None:
            return None
        return self._type_for_path(field.type_ref, rest) if rest else field.type_ref

    def _value_compatible(self, type_ref: TypeRef, raw_value: str) -> bool:
        value = parse_literal(raw_value)
        if type_ref.name == "optional":
            return value is None or self._value_compatible(type_ref.args[0], raw_value)
        if type_ref.name == "list":
            return isinstance(value, list)
        if type_ref.name == "string":
            return isinstance(value, str)
        if type_ref.name == "uuid":
            return isinstance(value, str) and bool(UUID_RE.match(value))
        if type_ref.name == "email":
            return isinstance(value, str) and bool(EMAIL_RE.match(value))
        if type_ref.name in {"decimal", "money"}:
            try:
                Decimal(str(value))
                return True
            except InvalidOperation:
                return False
        if type_ref.name == "int":
            return isinstance(value, int) and not isinstance(value, bool)
        if type_ref.name == "bool":
            return isinstance(value, bool)
        if type_ref.name in {"date", "datetime"}:
            return isinstance(value, str)
        if type_ref.name in self.enums:
            return str(value) in set(self.enums[type_ref.name].values)
        if type_ref.name in self.records:
            return isinstance(value, dict)
        return True

    def error(self, code: str, node: Any, message: str) -> None:
        self.diagnostics.add(code, "error", node.loc.file, node.loc.line, node.loc.column, message)


def parse_literal(raw: str) -> Any:
    raw = raw.strip()
    if raw.startswith('"') and raw.endswith('"'):
        return bytes(raw[1:-1], "utf-8").decode("unicode_escape")
    if raw == "true":
        return True
    if raw == "false":
        return False
    if raw == "null":
        return None
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        return [parse_literal(part.strip()) for part in inner.split(",")]
    try:
        if "." in raw:
            return Decimal(raw)
        return int(raw)
    except (ValueError, InvalidOperation):
        return raw
