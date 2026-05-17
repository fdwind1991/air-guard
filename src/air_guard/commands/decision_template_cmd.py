"""air decision-template command."""

from __future__ import annotations

import json

from air_guard.project.decisions import decision_templates


def run(args) -> int:
    print(json.dumps(decision_templates(), sort_keys=True, indent=2))
    return 0
