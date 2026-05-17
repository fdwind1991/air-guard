"""air candidates command."""

from __future__ import annotations

import json

from air_guard.commands.common import load_project_config
from air_guard.project.candidates import load_candidates


def run(args) -> int:
    config = load_project_config(args)
    data = load_candidates(config.candidates_path())
    if args.json:
        print(json.dumps(data, sort_keys=True, indent=2))
    else:
        for candidate in data.get("candidates", []):
            print(f"{candidate.get('id')} {candidate.get('status')} {candidate.get('file')}:{candidate.get('line')} {candidate.get('reason')}")
    return 0
