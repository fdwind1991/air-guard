"""Source location helpers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SourceLocation:
    file: str
    line: int
    column: int

    def as_dict(self) -> dict[str, object]:
        return {"file": self.file, "line": self.line, "column": self.column}
