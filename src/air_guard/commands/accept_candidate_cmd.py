"""air accept-candidate and reject-candidate commands."""

from __future__ import annotations

import re

from air_guard.commands.common import load_project_config
from air_guard.project.candidates import find_candidate, load_candidates, write_candidates
from air_guard.project.decisions import load_decisions, write_decisions


def run_accept(args) -> int:
    config = load_project_config(args)
    data = load_candidates(config.candidates_path())
    candidate = find_candidate(data, args.candidate_id)
    if not candidate:
        print(f"Candidate not found: {args.candidate_id}")
        return 1
    if candidate.get("status") == "accepted":
        print(f"Candidate already accepted: {args.candidate_id}")
        return 0
    existing_source = config.contract_path().read_text() if config.contract_path().exists() else ""
    module = _module_name(existing_source) or "business.v1"
    name = _safe_identifier(candidate.get("suggested_contract_name") or "candidate_contract")
    input_name = "".join(part.title() for part in name.split("_")) + "Input"
    skeleton = f"""

# Candidate {args.candidate_id}: {candidate.get('reason')}
{input_name}(
  value: string
)

{name}({input_name} input) -> string
  pure
  ensures result != ""
  example pending:
    input.value = "pending"
    => result = "pending"
"""
    config.contract_path().parent.mkdir(parents=True, exist_ok=True)
    if _module_name(existing_source):
        with config.contract_path().open("a") as handle:
            handle.write(skeleton)
    else:
        config.contract_path().write_text(f"module {module}\n" + existing_source.rstrip() + skeleton)
    candidate["status"] = "accepted"
    candidate["requires_user_decision"] = True
    write_candidates(config.candidates_path(), data)
    decisions = load_decisions(config.decisions_path())
    decisions.setdefault("business_decisions", []).append(
        {
            "id": f"DEC-{args.candidate_id[5:]}",
            "status": "pending",
            "summary": f"Candidate {args.candidate_id} skeleton needs complete business semantics.",
            "related_contracts": [f"{module}.{name}"],
            "reason": "AIR created a generic skeleton and cannot infer missing business semantics.",
        }
    )
    write_decisions(config.decisions_path(), decisions)
    print(f"Accepted candidate {args.candidate_id} into {config.contract_path()}")
    return 0


def run_reject(args) -> int:
    config = load_project_config(args)
    data = load_candidates(config.candidates_path())
    candidate = find_candidate(data, args.candidate_id)
    if not candidate:
        print(f"Candidate not found: {args.candidate_id}")
        return 1
    candidate["status"] = "rejected"
    candidate["requires_user_decision"] = False
    if args.reason:
        candidate["rejection_reason"] = args.reason
    write_candidates(config.candidates_path(), data)
    decisions = load_decisions(config.decisions_path())
    decisions.setdefault("rejected_candidates", []).append({"id": args.candidate_id, "status": "rejected", "reason": args.reason or "Rejected by user."})
    write_decisions(config.decisions_path(), decisions)
    print(f"Rejected candidate {args.candidate_id}")
    return 0


def _safe_identifier(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_").lower()
    if not value or value[0].isdigit():
        value = "candidate_" + value
    return value


def _module_name(source: str) -> str | None:
    for line in source.splitlines():
        stripped = line.strip()
        if stripped.startswith("module "):
            return stripped.split(None, 1)[1].strip()
    return None
