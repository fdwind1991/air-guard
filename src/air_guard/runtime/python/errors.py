"""Python runtime exceptions for generated AIR wrappers."""


class ContractViolationError(Exception):
    """Base error for AIR contract violations."""


class PreconditionViolationError(ContractViolationError):
    """Raised when a requires clause fails."""


class PostconditionViolationError(ContractViolationError):
    """Raised when an ensures clause fails."""


class ValidationError(ContractViolationError):
    """Raised when generated validation fails."""
