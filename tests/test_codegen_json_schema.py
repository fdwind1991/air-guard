import json

from air_guard.targets.json_schema.generator import JsonSchemaGenerator
from tests.helpers import sample_graph


def test_json_schema_generated():
    file = JsonSchemaGenerator().render(sample_graph(), "out")[0]
    schema = json.loads(file.content)
    assert schema["$schema"].endswith("2020-12/schema")
    assert "Customer" in schema["$defs"]
