from air_guard.graph.duplicate_detector import detect_duplicates, normalized_pair
from tests.helpers import sample_graph


def test_exact_duplicate_rejected():
    graph = sample_graph()
    duplicate = dict(next(c for c in graph["contracts"] if c["name"] == "Customer"))
    duplicate["contract_id"] = "business.v1.Client"
    duplicate["name"] = "Client"
    graph["contracts"].append(duplicate)
    findings = detect_duplicates(graph, threshold=0.99)
    assert any(f.kind == "exact" for f in findings)


def test_exact_duplicate_function_rejected():
    graph = sample_graph()
    duplicate = dict(next(c for c in graph["contracts"] if c["kind"] == "function"))
    duplicate["contract_id"] = "business.v1.compute_discount"
    duplicate["name"] = "compute_discount"
    graph["contracts"].append(duplicate)
    findings = detect_duplicates(graph, threshold=0.99)
    assert any(f.kind == "exact" for f in findings)


def test_similar_record_and_function_flagged_and_threshold_works():
    graph = sample_graph()
    customer = next(c for c in graph["contracts"] if c["name"] == "Customer")
    client = {**customer, "contract_id": "business.v1.Client", "name": "Client", "semantic_hash": "sha256:x"}
    client["fields"] = [*client["fields"], {"name": "label", "type": {"kind": "primitive", "name": "string"}, "constraints": []}]
    graph["contracts"].append(client)
    assert any(f.kind == "similar" for f in detect_duplicates(graph, threshold=0.5))
    similar_record = next(f for f in detect_duplicates(graph, threshold=0.5) if f.kind == "similar")
    assert similar_record.diagnostic(fail_on_similar=False).severity == "warning"
    assert not [f for f in detect_duplicates(graph, threshold=1.01) if f.kind == "similar"]

    function = next(c for c in graph["contracts"] if c["kind"] == "function")
    clone = {**function, "contract_id": "business.v1.compute_discount", "name": "compute_discount", "semantic_hash": "sha256:y"}
    clone["ensures"] = clone["ensures"][:1]
    graph["contracts"].append(clone)
    similar_function = next(f for f in detect_duplicates(graph, threshold=0.5) if f.kind == "similar" and "compute_discount" in f.right)
    assert similar_function.diagnostic(fail_on_similar=False).severity == "warning"


def test_accepted_similar_contract_marks_finding_accepted():
    graph = sample_graph()
    customer = next(c for c in graph["contracts"] if c["name"] == "Customer")
    client = {**customer, "contract_id": "business.v1.Client", "name": "Client", "semantic_hash": "sha256:x"}
    client["fields"] = [*client["fields"], {"name": "label", "type": {"kind": "primitive", "name": "string"}, "constraints": []}]
    graph["contracts"].append(client)
    finding = next(f for f in detect_duplicates(graph, threshold=0.5, accepted_pairs={normalized_pair("business.v1.Client", "business.v1.Customer")}) if f.kind == "similar")
    assert finding.accepted
    diagnostic = finding.diagnostic(fail_on_similar=True)
    assert diagnostic.severity == "warning"
    assert "accepted similar contracts" in diagnostic.message
