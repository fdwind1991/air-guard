from air_guard.targets.react.generator import ReactGenerator
from tests.helpers import sample_graph


def test_react_metadata_generated():
    file = ReactGenerator().render(sample_graph(), "out")[0]
    assert file.path == "out/contracts.forms.ts"
    assert "AIR_FORM_METADATA" in file.content
    assert "Customer" in file.content
