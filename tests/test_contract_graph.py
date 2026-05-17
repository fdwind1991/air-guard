from air_guard.core.parser import parse_source
from air_guard.core.checker import check_document
from air_guard.graph.contract_graph import build_contract_graph, graph_to_json
from tests.helpers import sample_source


def test_graph_builds_stable_contracts_and_dependencies():
    graph = build_contract_graph(parse_source(sample_source(), "air/contracts.air"))
    assert graph["source_hash"].startswith("sha256:")
    assert graph["graph_hash"].startswith("sha256:")
    ids = [contract["contract_id"] for contract in graph["contracts"]]
    assert ids == sorted(ids)
    assert "business.v1.Customer" in ids
    assert any(edge["from"] == "business.v1.calculate_discount" and edge["to"] == "business.v1.Customer" for edge in graph["edges"])


def test_graph_json_deterministic_and_semantic_hash_ignores_irrelevant_whitespace():
    source_a = "module business.v1\nStatus = active | draft\nItem(id: uuid, status: Status)\n"
    source_b = "module business.v1\n\nStatus = active | draft\n\nItem(\n  id: uuid,\n  status: Status\n)\n"
    graph_a = build_contract_graph(parse_source(source_a, "a.air"))
    graph_b = build_contract_graph(parse_source(source_b, "b.air"))
    assert graph_to_json(graph_a) == graph_to_json(graph_a)
    item_a = next(c for c in graph_a["contracts"] if c["name"] == "Item")
    item_b = next(c for c in graph_b["contracts"] if c["name"] == "Item")
    assert item_a["semantic_hash"] == item_b["semantic_hash"]
    assert graph_a["source_hash"] != graph_b["source_hash"]
