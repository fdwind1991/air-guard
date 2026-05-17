from air_guard.targets.typescript.generator import TypeScriptGenerator
from tests.helpers import sample_graph


def test_typescript_generated():
    file = TypeScriptGenerator().render(sample_graph(), "out")[0]
    assert file.path == "out/contracts.ts"
    assert "Graph-Hash:" in file.content
    assert "export interface Customer" in file.content
