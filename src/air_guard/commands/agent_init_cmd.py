"""air agent-init command."""

from __future__ import annotations

from air_guard.commands.common import load_project_config
from air_guard.governance.agent_policy import write_agent_policy


def run(args) -> int:
    try:
        root = load_project_config(args).root
    except FileNotFoundError:
        root = args.project
    path = write_agent_policy(root, force=args.force)
    print(f"Wrote AIR agent policy to {path}")
    return 0
