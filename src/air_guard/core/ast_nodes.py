"""AST nodes for compact AIR source."""

from __future__ import annotations

from dataclasses import dataclass, field

from air_guard.core.source_map import SourceLocation


@dataclass(frozen=True, slots=True)
class TypeRef:
    name: str
    args: tuple["TypeRef", ...] = ()

    def canonical(self) -> dict[str, object]:
        if self.name in {"list", "optional"}:
            return {"kind": self.name, "of": self.args[0].canonical()}
        return {"kind": "named", "name": self.name}

    def display(self) -> str:
        if self.args:
            return f"{self.name}<{', '.join(arg.display() for arg in self.args)}>"
        return self.name


@dataclass(frozen=True, slots=True)
class ConstraintDecl:
    expr: str
    loc: SourceLocation


@dataclass(frozen=True, slots=True)
class EffectDecl:
    kind: str
    target: str | None
    loc: SourceLocation

    def display(self) -> str:
        return self.kind if self.target is None else f"{self.kind}:{self.target}"


@dataclass(frozen=True, slots=True)
class FieldDecl:
    name: str
    type_ref: TypeRef
    constraints: tuple[ConstraintDecl, ...]
    loc: SourceLocation


@dataclass(frozen=True, slots=True)
class ParamDecl:
    name: str
    type_ref: TypeRef
    loc: SourceLocation


@dataclass(frozen=True, slots=True)
class ExampleAssignment:
    path: str
    value: str
    loc: SourceLocation


@dataclass(frozen=True, slots=True)
class ExampleExpectation:
    path: str
    value: str
    loc: SourceLocation


@dataclass(frozen=True, slots=True)
class ExampleDecl:
    name: str
    assignments: tuple[ExampleAssignment, ...]
    expectations: tuple[ExampleExpectation, ...]
    loc: SourceLocation


@dataclass(frozen=True, slots=True)
class ModuleDecl:
    name: str
    loc: SourceLocation


@dataclass(frozen=True, slots=True)
class EnumDecl:
    name: str
    values: tuple[str, ...]
    loc: SourceLocation


@dataclass(frozen=True, slots=True)
class RecordDecl:
    name: str
    fields: tuple[FieldDecl, ...]
    loc: SourceLocation


@dataclass(frozen=True, slots=True)
class FunctionDecl:
    name: str
    params: tuple[ParamDecl, ...]
    return_type: TypeRef
    effects: tuple[EffectDecl, ...]
    requires: tuple[ConstraintDecl, ...]
    ensures: tuple[ConstraintDecl, ...]
    examples: tuple[ExampleDecl, ...]
    loc: SourceLocation


Declaration = EnumDecl | RecordDecl | FunctionDecl


@dataclass(frozen=True, slots=True)
class AirDocument:
    file: str
    module: ModuleDecl | None
    declarations: tuple[Declaration, ...] = field(default_factory=tuple)
    source_text: str = ""

    def module_name(self) -> str:
        return self.module.name if self.module else ""
