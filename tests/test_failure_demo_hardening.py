from __future__ import annotations

import json
from pathlib import Path

from tests.helpers import init_project, run_air


def test_failure_demo_project_exercises_guard_blockers_and_decision_gates(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    contracts = project / "air" / "contracts.air"
    contracts.write_text(contracts.read_text() + "\nClient(id: uuid, email: email, status: CustomerStatus, label: string)\n")
    config = project / "air" / "air.toml"
    config.write_text(config.read_text().replace("block_similar_contracts = false", "block_similar_contracts = true").replace("similarity_threshold = 0.78", "similarity_threshold = 0.5"))
    assert run_air(["generate", "--project", str(project)], Path.cwd()).returncode == 0

    src = project / "src"
    src.mkdir(exist_ok=True)
    (src / "contracted.py").write_text("# AIR-CONTRACT: business.v1.calculate_discount\ndef calculate_discount_impl():\n    return None\n")
    (src / "uncontracted.py").write_text("def calculate_threshold():\n    return 10\n")
    (project / "air" / "contract_candidates.json").write_text(
        json.dumps(
            {
                "candidates": [
                    {
                        "id": "CAND-0001",
                        "status": "pending",
                        "source": "scan",
                        "file": "src/uncontracted.py",
                        "line": 1,
                        "reason": "Function name calculate_threshold looks like business logic and has no AIR-CONTRACT marker.",
                        "suggested_contract_name": "calculate_threshold",
                        "suggested_kind": "function",
                        "confidence": "heuristic",
                        "requires_user_decision": True,
                    }
                ]
            },
            sort_keys=True,
            indent=2,
        )
    )
    generated = project / "src" / "generated" / "air_ts" / "contracts.ts"
    generated.write_text(generated.read_text() + "// manual edit for failure demo\n")

    guard = run_air(["guard", "--project", str(project)], Path.cwd())
    assert guard.returncode == 1
    assert "NEEDS_USER_DECISION" in guard.stdout
    assert "AIR-DRIFT-003" in guard.stdout
    assert "AIR-AGENT-003" in guard.stdout
    assert "AIR-AGENT-005" in guard.stdout
    assert "AIR-AGENT-007" in guard.stdout
