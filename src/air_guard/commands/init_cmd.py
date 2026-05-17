"""air init command."""

from __future__ import annotations

from pathlib import Path

from air_guard.governance.agent_policy import write_agent_policy
from air_guard.project.candidates import default_candidates, write_candidates
from air_guard.project.config import ALL_TARGETS, default_air_toml, default_target_out, default_target_tests, parse_target_list
from air_guard.project.decisions import default_decisions, write_decisions


COMPACT_EXAMPLE = """module business.v1

CustomerStatus = standard | premium | blocked

Customer(
  id: uuid,
  email: email,
  status: CustomerStatus
)

Order(
  id: uuid,
  total: decimal >= 0
)

Discount(
  amount: decimal >= 0
)

calculate_discount(Customer customer, Order order) -> Discount
  pure
  requires order.total >= 0
  requires customer.status in [standard, premium]
  ensures result.amount >= 0
  ensures result.amount <= order.total
  example premium:
    customer.id = "11111111-1111-1111-1111-111111111111"
    customer.email = "premium@example.com"
    customer.status = premium
    order.id = "22222222-2222-2222-2222-222222222222"
    order.total = 100.00
    => amount = 10.00
  example standard:
    customer.id = "33333333-3333-3333-3333-333333333333"
    customer.email = "standard@example.com"
    customer.status = standard
    order.id = "44444444-4444-4444-4444-444444444444"
    order.total = 100.00
    => amount = 0.00
"""

EMPTY_CONTRACTS = """# AIR compact contracts.
# Add module, enum, record, and function contract declarations here.
"""


def run(args) -> int:
    root = Path(args.path).resolve()
    air_dir = root / "air"
    targets = parse_target_list(args.target) or list(ALL_TARGETS)
    files = {
        air_dir / "air.toml": default_air_toml(targets),
        air_dir / "contracts.air": EMPTY_CONTRACTS if args.empty else COMPACT_EXAMPLE,
    }
    protected_paths = [*files, air_dir / "decisions.json", air_dir / "contract_candidates.json", root / "AGENTS.md"]
    for path in protected_paths:
        if path.exists() and not args.force:
            print(f"Refusing to overwrite {path}; pass --force")
            return 1
    air_dir.mkdir(parents=True, exist_ok=True)
    for path, content in files.items():
        path.write_text(content)
    write_decisions(air_dir / "decisions.json", default_decisions())
    write_candidates(air_dir / "contract_candidates.json", default_candidates())
    for target in targets:
        (root / default_target_out(target)).mkdir(parents=True, exist_ok=True)
        tests = default_target_tests(target)
        if tests:
            (root / tests).mkdir(parents=True, exist_ok=True)
    write_agent_policy(root, force=args.force)
    print(f"Initialized AIR Guard project at {root}")
    return 0
