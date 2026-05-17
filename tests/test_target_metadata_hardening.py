from __future__ import annotations

from air_guard.targets.json_schema.generator import JsonSchemaGenerator
from air_guard.targets.php.generator import PhpGenerator
from air_guard.targets.python.generator import PythonGenerator
from air_guard.targets.react.generator import ReactGenerator
from air_guard.targets.sql.generator import SqlGenerator
from air_guard.targets.swift.generator import SwiftGenerator
from air_guard.targets.typescript.generator import TypeScriptGenerator
from tests.helpers import sample_graph


def test_all_targets_emit_required_metadata_and_no_absolute_paths():
    graph = sample_graph()
    files = [
        TypeScriptGenerator().render(graph, "out")[0],
        ReactGenerator().render(graph, "out")[0],
        PythonGenerator().render(graph, "out", "tests/out")[0],
        PhpGenerator().render(graph, "out")[0],
        SqlGenerator().render(graph, "out")[0],
        SwiftGenerator().render(graph, "out")[0],
        JsonSchemaGenerator().render(graph, "out")[0],
    ]
    for generated in files:
        content = generated.content
        assert "AIR Guard" in content
        assert graph["graph_hash"] in content
        assert "0.1.0" in content
        assert "air-target-" in content
        assert "business.v1." in content
        assert "/Volumes/" not in content
        assert "/private/" not in content
        assert "Generated on" not in content
        assert "timestamp" not in content.lower()
