import json
from pathlib import Path

from tests.helpers import init_project, run_air


def test_cli_graph_works(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    out = tmp_path / "graph.json"
    result = run_air(["graph", "--project", str(project), "--out", str(out)], Path.cwd())
    assert result.returncode == 0
    assert json.loads(out.read_text())["graph_hash"].startswith("sha256:")
