import json
from pathlib import Path

from air_guard.graph.contract_graph import graph_to_json
from air_guard.targets.json_schema.generator import JsonSchemaGenerator
from air_guard.targets.php.generator import PhpGenerator
from air_guard.targets.python.generator import PythonGenerator
from air_guard.targets.react.generator import ReactGenerator
from air_guard.targets.sql.generator import SqlGenerator
from air_guard.targets.swift.generator import SwiftGenerator
from air_guard.targets.typescript.generator import TypeScriptGenerator
from tests.helpers import sample_graph


def test_golden_graph_matches_compact_source():
    graph = sample_graph()
    golden = Path("tests/golden/graph.json").read_text()
    assert json.loads(graph_to_json(graph)) == json.loads(golden)


def test_golden_generated_targets_match():
    graph = sample_graph()
    expected = {
        "tests/golden/typescript/contracts.ts": TypeScriptGenerator().render(graph, "src/generated/air_ts")[0].content,
        "tests/golden/react/contracts.forms.ts": ReactGenerator().render(graph, "src/generated/air_react")[0].content,
        "tests/golden/python/contracts.py": PythonGenerator().render(graph, "src/generated/air_py", "tests/generated/air_py")[0].content,
        "tests/golden/php/Contracts.php": PhpGenerator().render(graph, "src/generated/air_php")[0].content,
        "tests/golden/sql/contracts.sql": SqlGenerator().render(graph, "database/generated/air")[0].content,
        "tests/golden/swift/Contracts.swift": SwiftGenerator().render(graph, "ios/generated/air")[0].content,
        "tests/golden/json_schema/contracts.schema.json": JsonSchemaGenerator().render(graph, "schemas/generated/air")[0].content,
    }
    for path, content in expected.items():
        assert Path(path).read_text() == content
