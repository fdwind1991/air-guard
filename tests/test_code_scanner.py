from pathlib import Path

from air_guard.governance.code_scanner import scan_code
from tests.helpers import sample_graph


def test_scanner_detects_markers_unknowns_and_candidates(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "ok.py").write_text("# AIR-CONTRACT: business.v1.calculate_discount\n")
    (src / "bad.py").write_text("# AIR-CONTRACT: business.v1.missing\n")
    (src / "rules.py").write_text("def calculate_rule():\n    return 1\n")
    (src / "generated").mkdir()
    (src / "generated" / "ignore.py").write_text("def calculate_ignore(): pass\n")
    diagnostics, candidates = scan_code(tmp_path, sample_graph(), ["src"], ["src/generated/**"], True)
    assert any(d.code == "AIR-AGENT-004" for d in diagnostics)
    assert any(d.code == "AIR-AGENT-003" for d in diagnostics)
    assert len(candidates) == 1
    assert candidates[0]["file"] == "src/rules.py"


def test_scanner_accepts_marker_comment_formats_and_configured_paths(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    files = {
        "py.py": "# AIR-CONTRACT: business.v1.calculate_discount\n",
        "ts.ts": "// AIR-CONTRACT: business.v1.calculate_discount\n",
        "js.js": "// AIR-CONTRACT: business.v1.calculate_discount\n",
        "react.tsx": "// AIR-CONTRACT: business.v1.calculate_discount\n",
        "php.php": "// AIR-CONTRACT: business.v1.calculate_discount\n",
        "sql.sql": "-- AIR-CONTRACT: business.v1.Order\n",
        "swift.swift": "// AIR-CONTRACT: business.v1.Customer\n",
    }
    for name, text in files.items():
        (src / name).write_text(text + "calculate status policy\n")
    ignored = tmp_path / "other"
    ignored.mkdir()
    (ignored / "rules.py").write_text("def calculate_rule(): return 1\n")
    diagnostics, candidates = scan_code(tmp_path, sample_graph(), ["src"], ["src/generated/**"], True)
    assert diagnostics == []
    assert candidates == []
