# AIR Guard Agent Policy

AIR_AGENT_POLICY_VERSION = "0.1"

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
