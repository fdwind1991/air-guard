"""Safe validation and evaluation for AIR constraint expressions."""

from __future__ import annotations

import ast
import dataclasses
import re
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Any

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
MATCHES_RE = re.compile(r"(?P<left>(?:[A-Za-z_][A-Za-z0-9_]*)(?:\.[A-Za-z_][A-Za-z0-9_]*)*)\s+matches\s+(?P<validator>email|uuid)\b")


class ConstraintError(ValueError):
    pass


def normalize_constraint(expr: str) -> str:
    expr = " ".join(expr.strip().split())
    expr = MATCHES_RE.sub(lambda m: f'matches({m.group("left")}, "{m.group("validator")}")', expr)
    return expr


def extract_constraint_paths(expr: str) -> set[str]:
    tree = _parse(expr)
    paths: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            paths.add(_attribute_path(node))
        elif isinstance(node, ast.Name) and node.id not in {"True", "False", "None", "len", "matches"}:
            paths.add(node.id)
    return {path for path in paths if not _looks_like_enum_literal(path)}


def validate_constraint(expr: str, context: dict[str, Any] | set[str] | None = None) -> str:
    normalized = normalize_constraint(expr)
    tree = _parse_normalized(normalized)
    allowed_paths, roots = _context_paths(context)
    _validate_node(tree, allowed_paths, roots)
    return normalized


def evaluate_constraint(expr: str, data: dict[str, Any] | Any) -> bool:
    try:
        normalized = validate_constraint(expr, set(_collect_data_paths(data)))
        tree = _parse_normalized(normalized)
        return bool(_eval_node(tree.body, data))
    except (ConstraintError, KeyError, AttributeError, TypeError, InvalidOperation):
        return False


def _parse(expr: str) -> ast.Expression:
    return _parse_normalized(normalize_constraint(expr))


def _parse_normalized(expr: str) -> ast.Expression:
    try:
        return ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ConstraintError(str(exc)) from exc


def _context_paths(context: dict[str, Any] | set[str] | None) -> tuple[set[str], set[str]]:
    if context is None:
        return set(), set()
    if isinstance(context, set):
        paths = set(context)
    else:
        paths = set(context.get("paths", set()))
    roots = {path.split(".", 1)[0] for path in paths}
    return paths, roots


def _validate_node(node: ast.AST, allowed_paths: set[str], roots: set[str]) -> None:
    if isinstance(node, ast.Expression):
        _validate_node(node.body, allowed_paths, roots)
    elif isinstance(node, ast.BoolOp):
        if not isinstance(node.op, (ast.And, ast.Or)):
            raise ConstraintError("Unsupported boolean operator")
        for value in node.values:
            _validate_node(value, allowed_paths, roots)
    elif isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, ast.Not):
            raise ConstraintError("Unsupported unary operator")
        _validate_node(node.operand, allowed_paths, roots)
    elif isinstance(node, ast.Compare):
        _validate_node(node.left, allowed_paths, roots)
        for op in node.ops:
            if not isinstance(op, (ast.Gt, ast.GtE, ast.Lt, ast.LtE, ast.Eq, ast.NotEq, ast.In, ast.NotIn)):
                raise ConstraintError("Unsupported comparison operator")
        for comparator in node.comparators:
            _validate_node(comparator, allowed_paths, roots)
    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in {"len", "matches"}:
            raise ConstraintError("Only len(...) and AIR validators are allowed")
        if node.keywords:
            raise ConstraintError("Keyword arguments are not allowed")
        if node.func.id == "len" and len(node.args) != 1:
            raise ConstraintError("len(...) expects one argument")
        if node.func.id == "matches":
            if len(node.args) != 2 or not isinstance(node.args[1], ast.Constant) or node.args[1].value not in {"email", "uuid"}:
                raise ConstraintError("matches validator expects email or uuid")
        for arg in node.args:
            _validate_node(arg, allowed_paths, roots)
    elif isinstance(node, ast.Attribute):
        path = _attribute_path(node)
        if any(part.startswith("__") for part in path.split(".")):
            raise ConstraintError("Dunder paths are not allowed")
        if allowed_paths and path not in allowed_paths:
            raise ConstraintError(f"Unknown path: {path}")
    elif isinstance(node, ast.Name):
        if node.id.startswith("__"):
            raise ConstraintError("Dunder names are not allowed")
        if node.id in {"True", "False", "None", "len", "matches"}:
            return
        if allowed_paths and node.id in roots and node.id not in allowed_paths:
            raise ConstraintError(f"Unknown path: {node.id}")
    elif isinstance(node, ast.List):
        for element in node.elts:
            _validate_node(element, allowed_paths, roots)
    elif isinstance(node, ast.Constant):
        if not isinstance(node.value, (str, int, float, bool, type(None))):
            raise ConstraintError("Unsupported literal")
    else:
        raise ConstraintError(f"Unsupported expression: {type(node).__name__}")


def _attribute_path(node: ast.Attribute) -> str:
    parts = []
    current: ast.AST = node
    while isinstance(current, ast.Attribute):
        parts.append(current.attr)
        current = current.value
    if not isinstance(current, ast.Name):
        raise ConstraintError("Unsupported path expression")
    parts.append(current.id)
    return ".".join(reversed(parts))


def _looks_like_enum_literal(path: str) -> bool:
    return "." not in path and path not in {"value", "result"}


def _eval_node(node: ast.AST, data: Any) -> Any:
    if isinstance(node, ast.BoolOp):
        values = [_eval_node(value, data) for value in node.values]
        return all(values) if isinstance(node.op, ast.And) else any(values)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not _eval_node(node.operand, data)
    if isinstance(node, ast.Compare):
        left = _eval_node(node.left, data)
        for op, comparator in zip(node.ops, node.comparators, strict=True):
            right = _eval_node(comparator, data)
            if not _compare(left, op, right):
                return False
            left = right
        return True
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id == "len":
            return len(_eval_node(node.args[0], data))
        if isinstance(node.func, ast.Name) and node.func.id == "matches":
            value = str(_eval_node(node.args[0], data))
            validator = _eval_node(node.args[1], data)
            return bool(EMAIL_RE.match(value)) if validator == "email" else bool(UUID_RE.match(value))
        raise ConstraintError("Unsupported call")
    if isinstance(node, ast.Attribute):
        return resolve_path(data, _attribute_path(node))
    if isinstance(node, ast.Name):
        if node.id == "True":
            return True
        if node.id == "False":
            return False
        if node.id == "None":
            return None
        try:
            return resolve_path(data, node.id)
        except (KeyError, AttributeError):
            return node.id
    if isinstance(node, ast.List):
        return [_eval_node(element, data) for element in node.elts]
    if isinstance(node, ast.Constant):
        if isinstance(node.value, float):
            return Decimal(str(node.value))
        return node.value
    raise ConstraintError(f"Unsupported expression: {type(node).__name__}")


def _compare(left: Any, op: ast.cmpop, right: Any) -> bool:
    left = normalize_value(left)
    right = normalize_value(right)
    if isinstance(op, ast.Gt):
        return left > right
    if isinstance(op, ast.GtE):
        return left >= right
    if isinstance(op, ast.Lt):
        return left < right
    if isinstance(op, ast.LtE):
        return left <= right
    if isinstance(op, ast.Eq):
        return left == right
    if isinstance(op, ast.NotEq):
        return left != right
    if isinstance(op, ast.In):
        return left in right
    if isinstance(op, ast.NotIn):
        return left not in right
    return False


def normalize_value(value: Any) -> Any:
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, str):
        try:
            return Decimal(value)
        except InvalidOperation:
            return value
    return value


def resolve_path(data: Any, path: str) -> Any:
    current = data
    for part in path.split("."):
        if dataclasses.is_dataclass(current):
            current = getattr(current, part)
        elif isinstance(current, dict):
            current = current[part]
        else:
            current = getattr(current, part)
    return current


def _collect_data_paths(data: Any, prefix: str = "") -> set[str]:
    paths: set[str] = set()
    if isinstance(data, dict):
        for key, value in data.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            paths.add(path)
            paths.update(_collect_data_paths(value, path))
    elif dataclasses.is_dataclass(data):
        for field in dataclasses.fields(data):
            path = f"{prefix}.{field.name}" if prefix else field.name
            paths.add(path)
            paths.update(_collect_data_paths(getattr(data, field.name), path))
    return paths
