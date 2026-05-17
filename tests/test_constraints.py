from decimal import Decimal

import pytest

from air_guard.core.constraints import ConstraintError, evaluate_constraint, extract_constraint_paths, normalize_constraint, validate_constraint


def test_constraint_validation_supported_shapes():
    paths = {"order", "order.total", "customer", "customer.status", "result", "result.amount", "value"}
    assert validate_constraint("order.total >= 0", paths)
    assert validate_constraint("0 <= result.amount <= order.total", paths)
    assert validate_constraint("customer.status in [standard, premium]", paths)
    assert validate_constraint("order.total >= 0 and result.amount <= order.total", paths)
    assert validate_constraint("not customer.status == blocked", paths)
    assert validate_constraint("value matches email", paths) == 'matches(value, "email")'
    assert validate_constraint("value matches uuid", paths)


def test_constraint_rejects_unsafe_expression():
    with pytest.raises(ConstraintError):
        validate_constraint("__import__('os').system('x')", {"value"})
    with pytest.raises(ConstraintError):
        validate_constraint("order.missing >= 0", {"order", "order.total"})


def test_constraint_evaluation_and_paths():
    data = {"order": {"total": Decimal("100")}, "result": {"amount": Decimal("10")}, "customer": {"status": "premium"}, "value": "a@example.com"}
    assert evaluate_constraint("order.total >= 0", data)
    assert evaluate_constraint("0 <= result.amount <= order.total", data)
    assert evaluate_constraint("customer.status in [standard, premium]", data)
    assert evaluate_constraint("value matches email", data)
    assert not evaluate_constraint("order.missing >= 0", data)
    assert "order.total" in extract_constraint_paths("order.total >= 0")
