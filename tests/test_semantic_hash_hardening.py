from __future__ import annotations

from air_guard.core.parser import parse_source
from air_guard.graph.contract_graph import build_contract_graph
from tests.helpers import sample_source


def _graph(source: str):
    return build_contract_graph(parse_source(source, "air/contracts.air"))


def _contract(graph, contract_id: str):
    return next(contract for contract in graph["contracts"] if contract["contract_id"] == contract_id)


def test_whitespace_change_preserves_semantic_hashes_but_changes_source_hash():
    compact = sample_source()
    spaced = compact.replace("Customer(\n", "\n\nCustomer(\n").replace("  id: uuid,\n", "  id: uuid,\n\n")
    graph_a = _graph(compact)
    graph_b = _graph(spaced)
    assert graph_a["source_hash"] != graph_b["source_hash"]
    hashes_a = {contract["contract_id"]: contract["semantic_hash"] for contract in graph_a["contracts"]}
    hashes_b = {contract["contract_id"]: contract["semantic_hash"] for contract in graph_b["contracts"]}
    assert hashes_a == hashes_b
    assert graph_a["graph_hash"] == graph_b["graph_hash"]


def test_real_contract_change_changes_graph_hash_and_function_semantic_hash():
    graph_a = _graph(sample_source())
    changed = sample_source().replace("ensures result.amount <= order.total", "ensures result.amount < order.total")
    graph_b = _graph(changed)
    assert graph_a["graph_hash"] != graph_b["graph_hash"]
    assert _contract(graph_a, "business.v1.calculate_discount")["semantic_hash"] != _contract(graph_b, "business.v1.calculate_discount")["semantic_hash"]
