from copy import deepcopy

from air_guard.graph.breaking_changes import detect_breaking_changes
from tests.helpers import sample_graph


def test_breaking_changes_records_and_enums():
    old = sample_graph()
    new = deepcopy(old)
    order = next(c for c in new["contracts"] if c["name"] == "Order")
    order["fields"] = [f for f in order["fields"] if f["name"] != "total"]
    customer = next(c for c in new["contracts"] if c["name"] == "Customer")
    customer["fields"][0]["type"] = {"kind": "primitive", "name": "string"}
    status = next(c for c in new["contracts"] if c["name"] == "CustomerStatus")
    status["values"] = ["standard", "premium", "vip"]
    changes = detect_breaking_changes(old, new)
    messages = [change.message for change in changes]
    assert any("Field removed" in message for message in messages)
    assert any("Field type changed" in message for message in messages)
    assert any("Enum value removed" in message for message in messages)
    assert any("Enum value added" in message for message in messages)


def test_breaking_changes_function_shape():
    old = sample_graph()
    new = deepcopy(old)
    function = next(c for c in new["contracts"] if c["kind"] == "function")
    function["return_type"] = {"kind": "primitive", "name": "string"}
    function["effects"] = ["writes:database.item"]
    function["params"] = function["params"][:1]
    changes = detect_breaking_changes(old, new)
    assert any("return type" in change.message for change in changes)
    assert any("effects" in change.message for change in changes)
    assert any("parameters" in change.message for change in changes)


def test_breaking_changes_removed_function_requires_ensures_and_example():
    old = sample_graph()
    removed = deepcopy(old)
    removed["contracts"] = [contract for contract in removed["contracts"] if contract["kind"] != "function"]
    assert any(change.category == "breaking" and "removed" in change.message for change in detect_breaking_changes(old, removed))

    new = deepcopy(old)
    function = next(c for c in new["contracts"] if c["kind"] == "function")
    function["requires"] = function["requires"][:1]
    function["ensures"] = function["ensures"][:1]
    function["examples"] = function["examples"][:1]
    changes = detect_breaking_changes(old, new)
    assert any(change.category == "potentially_breaking" and "requires" in change.message for change in changes)
    assert any(change.category == "potentially_breaking" and "ensures" in change.message for change in changes)
    assert any(change.category == "potentially_breaking" and "example" in change.message for change in changes)
