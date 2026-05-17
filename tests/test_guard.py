import json
from pathlib import Path

from air_guard.commands.generate_cmd import check_generated_files, write_generated_files
from air_guard.commands.common import load_checked_graph
from air_guard.governance.guard import run_guard
from air_guard.project.config import load_config
from tests.helpers import init_project


def _generated_project(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    config = load_config(project)
    _, graph, _ = load_checked_graph(config)
    write_generated_files(config, graph)
    return project, config


def test_guard_passes_after_generation(tmp_path):
    _, config = _generated_project(tmp_path)
    report = run_guard(config, check_generated=check_generated_files)
    assert report.status == "PASS"


def test_guard_missing_and_outdated_policy_need_user_decision(tmp_path):
    project, config = _generated_project(tmp_path)
    (project / "AGENTS.md").unlink()
    missing = run_guard(config, check_generated=check_generated_files)
    assert missing.status == "NEEDS_USER_DECISION"
    assert any(d.code == "AIR-AGENT-001" for d in missing.diagnostics)
    (project / "AGENTS.md").write_text("AIR_AGENT_POLICY_VERSION = \"0.0\"\n")
    outdated = run_guard(config, check_generated=check_generated_files)
    assert outdated.status == "NEEDS_USER_DECISION"
    assert any(d.code == "AIR-AGENT-002" for d in outdated.diagnostics)


def test_guard_needs_user_decision_for_uncontracted_logic(tmp_path):
    project, config = _generated_project(tmp_path)
    src = project / "src"
    src.mkdir(exist_ok=True)
    (src / "rules.py").write_text("def calculate_threshold():\n    return 10\n")
    report = run_guard(config, check_generated=check_generated_files)
    assert report.status == "NEEDS_USER_DECISION"
    assert any(d.code == "AIR-AGENT-003" for d in report.diagnostics)


def test_guard_blocks_unknown_marker_and_accepts_valid_marker(tmp_path):
    project, config = _generated_project(tmp_path)
    src = project / "src"
    src.mkdir(exist_ok=True)
    (src / "valid.py").write_text("# AIR-CONTRACT: business.v1.calculate_discount\ndef calculate_discount_impl():\n    return None\n")
    valid = run_guard(config, check_generated=check_generated_files)
    assert valid.status == "PASS"
    (src / "unknown.py").write_text("# AIR-CONTRACT: business.v1.missing\ndef calculate_missing():\n    return None\n")
    unknown = run_guard(config, check_generated=check_generated_files)
    assert unknown.status == "BLOCK"
    assert any(d.code == "AIR-AGENT-004" for d in unknown.diagnostics)


def test_guard_ignores_generated_folders_but_blocks_generated_drift(tmp_path):
    project, config = _generated_project(tmp_path)
    generated_business_like = project / "src" / "generated" / "air_ts" / "extra.ts"
    generated_business_like.write_text("function calculateGeneratedRule() { return 1 }\n")
    ignored = run_guard(config, check_generated=check_generated_files)
    assert not any(d.code == "AIR-AGENT-003" and d.file.endswith("extra.ts") for d in ignored.diagnostics)

    generated = project / "src" / "generated" / "air_ts" / "contracts.ts"
    generated.write_text(generated.read_text() + "// manual edit\n")
    drift = run_guard(config, check_generated=check_generated_files)
    assert drift.status == "BLOCK"
    assert any(d.code == "AIR-DRIFT-003" for d in drift.diagnostics)


def test_guard_pending_candidate_and_blocking_similar_contract_need_user_decision(tmp_path):
    project, config = _generated_project(tmp_path)
    candidates = {
        "candidates": [
            {
                "id": "CAND-0001",
                "status": "pending",
                "source": "scan",
                "file": "src/rules.py",
                "line": 1,
                "reason": "pending business decision",
                "requires_user_decision": True,
            }
        ]
    }
    (project / "air" / "contract_candidates.json").write_text(json.dumps(candidates))
    pending = run_guard(config, check_generated=check_generated_files)
    assert pending.status == "NEEDS_USER_DECISION"
    assert any(d.code == "AIR-AGENT-005" for d in pending.diagnostics)

    (project / "air" / "contract_candidates.json").write_text('{"candidates":[]}\n')
    contracts = project / "air" / "contracts.air"
    contracts.write_text(contracts.read_text() + "\nClient(id: uuid, email: email, status: CustomerStatus, label: string)\n")
    config_text = project / "air" / "air.toml"
    config_text.write_text(config_text.read_text().replace("block_similar_contracts = false", "block_similar_contracts = true").replace("similarity_threshold = 0.78", "similarity_threshold = 0.5"))
    config = load_config(project)
    _, graph, _ = load_checked_graph(config)
    write_generated_files(config, graph)
    similar = run_guard(config, check_generated=check_generated_files)
    assert similar.status == "NEEDS_USER_DECISION"
    assert any(d.code == "AIR-AGENT-007" for d in similar.diagnostics)
