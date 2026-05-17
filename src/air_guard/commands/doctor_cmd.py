"""air doctor command."""

from __future__ import annotations

from air_guard.commands.common import load_project_config
from air_guard.core.parser import parse_file
from air_guard.core.checker import check_document
from air_guard.graph.contract_graph import build_contract_graph
from air_guard.graph.duplicate_detector import detect_duplicates
from air_guard.governance.agent_policy import validate_agent_policy
from air_guard.project.candidates import load_candidates
from air_guard.project.decisions import accepted_similar_pairs, load_decisions
from air_guard.project.lockfile import load_lockfile


def run(args) -> int:
    try:
        config = load_project_config(args)
    except FileNotFoundError as exc:
        print(f"config: missing ({exc})")
        return 1
    print(f"config: ok ({config.root / 'air' / 'air.toml'})")
    print(f"contracts: {'ok' if config.contract_path().exists() else 'missing'} ({config.contract_path()})")
    graph = None
    if config.contract_path().exists():
        document = parse_file(config.contract_path())
        check = check_document(document)
        print(f"check: {'ok' if check.ok else 'errors'}")
        if check.ok:
            graph = build_contract_graph(document)
            print(f"graph: ok ({graph['graph_hash']})")
    decisions = load_decisions(config.decisions_path())
    print(f"decisions: ok ({len(decisions.get('business_decisions', []))} business decisions)")
    candidates = load_candidates(config.candidates_path())
    print(f"candidates: ok ({len(candidates.get('candidates', []))} candidates)")
    lock = load_lockfile(config.lockfile_path())
    print(f"lockfile: {'ok' if lock else 'missing'}")
    if graph:
        duplicates = detect_duplicates(graph, config.governance.similarity_threshold, accepted_similar_pairs(decisions))
        print(f"duplicates: {len(duplicates)} finding(s)")
    print(f"agent policy: {'ok' if not validate_agent_policy(config.root) else 'missing/outdated'}")
    for name, target in sorted(config.targets.items()):
        print(f"target {name}: {'enabled' if target.enabled else 'disabled'} -> {target.out}")
    print("governance: ok")
    return 0
