"""Runtime normalization and path helpers."""

from __future__ import annotations

import dataclasses
from decimal import Decimal
from enum import Enum
from typing import Any


def dataclass_to_dict(value: Any) -> Any:
    if dataclasses.is_dataclass(value):
        return {field.name: dataclass_to_dict(getattr(value, field.name)) for field in dataclasses.fields(value)}
    if isinstance(value, list):
        return [dataclass_to_dict(item) for item in value]
    if isinstance(value, dict):
        return {key: dataclass_to_dict(item) for key, item in value.items()}
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Decimal):
        return str(value)
    return value


def normalize_enum(value: Any) -> Any:
    return value.value if isinstance(value, Enum) else value


def normalize_decimal(value: Any) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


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
