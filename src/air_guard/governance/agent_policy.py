"""AIR agent policy generation and validation."""

from __future__ import annotations

from pathlib import Path

from air_guard.core.diagnostics import Diagnostic
from air_guard.version import AIR_AGENT_POLICY_VERSION


def air_policy_text() -> str:
    return f"""# AIR Guard Agent Policy

AIR_AGENT_POLICY_VERSION = "{AIR_AGENT_POLICY_VERSION}"

- AIR contracts are source of truth.
- The contract graph is the governance truth.
- Before changing business logic, inspect air/contracts.air and air graph.
- Never introduce business logic directly in implementation code without an AIR contract.
- If no matching contract exists, stop and ask the user.
- If a similar contract exists, stop and ask the user whether to reuse, extend, or create new.
- Never modify generated files manually.
- After changing AIR contracts, run:
  - air check
  - air graph
  - air duplicates
  - air generate
  - air generate --check
  - air guard
- If air guard returns NEEDS_USER_DECISION, do not continue implementation.
- If business requirements are ambiguous, ask the user.
- Do not invent percentages, thresholds, statuses, workflow rules, eligibility rules, pricing rules, validation rules, side effects, permission rules, or approval rules.
- Every business implementation file must reference at least one AIR-CONTRACT marker if configured.
- Generated artifacts are not source of truth.
- Do not bypass AIR guard.
"""


def write_agent_policy(root: str | Path, force: bool = False) -> Path:
    path = Path(root) / "AGENTS.md"
    policy = air_policy_text()
    if path.exists() and not force:
        text = path.read_text()
        if f'AIR_AGENT_POLICY_VERSION = "{AIR_AGENT_POLICY_VERSION}"' in text:
            return path
        path.write_text(text.rstrip() + "\n\n" + policy)
    else:
        path.write_text(policy)
    return path


def validate_agent_policy(root: str | Path) -> list[Diagnostic]:
    path = Path(root) / "AGENTS.md"
    if not path.exists():
        return [Diagnostic("AIR-AGENT-001", "error", str(path), 1, 1, "AIR agent policy is missing")]
    text = path.read_text()
    if f'AIR_AGENT_POLICY_VERSION = "{AIR_AGENT_POLICY_VERSION}"' not in text:
        return [Diagnostic("AIR-AGENT-002", "error", str(path), 1, 1, "AIR agent policy is outdated")]
    return []
