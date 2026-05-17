from pathlib import Path

from tests.helpers import init_project, run_air


def test_cli_agent_init_works(tmp_path):
    project = init_project(tmp_path, Path.cwd())
    (project / "AGENTS.md").unlink()
    result = run_air(["agent-init", "--project", str(project)], Path.cwd())
    assert result.returncode == 0
    assert 'AIR_AGENT_POLICY_VERSION = "0.1"' in (project / "AGENTS.md").read_text()
