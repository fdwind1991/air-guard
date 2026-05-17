from pathlib import Path

from air_guard.project.config import default_air_toml, load_config, parse_target_list


def test_config_loads_defaults(tmp_path):
    air = tmp_path / "air"
    air.mkdir()
    (air / "air.toml").write_text(default_air_toml(["typescript"]))
    config = load_config(tmp_path)
    assert config.contracts == "air/contracts.air"
    assert config.targets["typescript"].enabled
    assert config.targets["json_schema"].out == "schemas/generated/air"


def test_target_list_normalizes_json_schema():
    assert parse_target_list("typescript,json-schema") == ["typescript", "json_schema"]
