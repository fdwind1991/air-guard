"""air diff command."""

from __future__ import annotations

import json
from pathlib import Path

from air_guard.graph.breaking_changes import detect_breaking_changes


def run(args) -> int:
    old_graph = json.loads(Path(args.old_graph).read_text())
    new_graph = json.loads(Path(args.new_graph).read_text())
    changes = detect_breaking_changes(old_graph, new_graph)
    print(json.dumps([change.as_dict() for change in changes], sort_keys=True, indent=2))
    return 1 if any(change.category == "breaking" for change in changes) else 0
