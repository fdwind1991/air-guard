"""Structured AIR guard review report."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from air_guard.core.diagnostics import Diagnostic

GuardStatus = Literal["PASS", "WARN", "BLOCK", "NEEDS_USER_DECISION"]


@dataclass
class ReviewReport:
    status: GuardStatus = "PASS"
    diagnostics: list[Diagnostic] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def add(self, diagnostic: Diagnostic, status: GuardStatus | None = None) -> None:
        self.diagnostics.append(diagnostic)
        if status:
            self.status = merge_status(self.status, status)
        elif diagnostic.severity == "error":
            self.status = merge_status(self.status, "BLOCK")
        elif diagnostic.severity == "warning":
            self.status = merge_status(self.status, "WARN")

    def as_text(self) -> str:
        lines = [self.status]
        lines.extend(d.format() for d in sorted(self.diagnostics, key=lambda d: (d.file, d.line, d.column, d.code)))
        lines.extend(self.notes)
        return "\n".join(lines) + "\n"


def merge_status(left: GuardStatus, right: GuardStatus) -> GuardStatus:
    order = {"PASS": 0, "WARN": 1, "BLOCK": 2, "NEEDS_USER_DECISION": 3}
    return left if order[left] >= order[right] else right
