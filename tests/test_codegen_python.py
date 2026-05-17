from air_guard.targets.python.generator import PythonGenerator
from tests.helpers import sample_graph


def test_python_generated():
    files = PythonGenerator().render(sample_graph(), "out", "tests/out")
    content = files[0].content
    assert "class CustomerStatus" in content
    assert "@dataclass" in content
    assert any(file.path == "tests/out/test_contracts.py" for file in files)
