import json
from copy import deepcopy
from pathlib import Path

from tests.helpers import sample_graph, write_json, run_air


def test_cli_diff_works(tmp_path):
    old = sample_graph()
    new = deepcopy(old)
    new["contracts"] = [contract for contract in new["contracts"] if contract["name"] != "Order"]
    old_path = tmp_path / "old.json"
    new_path = tmp_path / "new.json"
    write_json(old_path, old)
    write_json(new_path, new)
    result = run_air(["diff", str(old_path), str(new_path)], Path.cwd())
    assert result.returncode == 1
    assert "Contract was removed" in result.stdout
