from pathlib import Path

from tests.helpers import run_air


def test_cli_decision_template_works():
    result = run_air(["decision-template"], Path.cwd())
    assert result.returncode == 0
    assert "new_business_rule" in result.stdout
