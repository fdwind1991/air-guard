"""Wrapper helpers for generated AIR Python projections."""

from __future__ import annotations

from typing import Any, Callable

from air_guard.core.constraints import evaluate_constraint
from air_guard.runtime.python.errors import PostconditionViolationError, PreconditionViolationError


def enforce_contract(
    function: Callable[..., Any],
    requires: list[str],
    ensures: list[str],
    arg_names: list[str],
) -> Callable[..., Any]:
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        data = {name: value for name, value in zip(arg_names, args, strict=False)}
        data.update(kwargs)
        for expr in requires:
            if not evaluate_constraint(expr, data):
                raise PreconditionViolationError(expr)
        result = function(*args, **kwargs)
        data["result"] = result
        for expr in ensures:
            if not evaluate_constraint(expr, data):
                raise PostconditionViolationError(expr)
        return result

    return wrapped
