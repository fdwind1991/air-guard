"""AIR project configuration."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from air_guard.version import AIR_VERSION

ALL_TARGETS = ("typescript", "react", "python", "php", "sql", "swift", "json_schema")
CLI_TARGETS = {"json-schema": "json_schema", "json_schema": "json_schema"}


@dataclass
class TargetConfig:
    name: str
    enabled: bool
    out: str
    tests: str | None = None
    options: dict[str, Any] = field(default_factory=dict)


@dataclass
class GovernanceBusinessLogicConfig:
    paths: list[str] = field(default_factory=lambda: ["src", "app", "lib", "database", "ios"])
    exclude: list[str] = field(default_factory=lambda: ["src/generated/**", "database/generated/**", "ios/generated/**", "build/**", "node_modules/**", ".venv/**"])
    require_contract_markers: bool = True


@dataclass
class GovernanceConfig:
    require_agent_policy: bool = True
    block_uncontracted_business_logic: bool = True
    block_similar_contracts: bool = False
    similarity_threshold: float = 0.78
    require_decision_for_breaking_changes: bool = True
    require_decision_for_candidates: bool = True
    business_logic: GovernanceBusinessLogicConfig = field(default_factory=GovernanceBusinessLogicConfig)


@dataclass
class CheckConfig:
    require_examples: bool = True
    require_effects: bool = True
    require_ensures: bool = True
    forbid_exact_duplicate_contracts: bool = True


@dataclass
class AirConfig:
    root: Path
    project_name: str = "generic-business-app"
    air_version: str = AIR_VERSION
    contracts: str = "air/contracts.air"
    targets: dict[str, TargetConfig] = field(default_factory=dict)
    checks: CheckConfig = field(default_factory=CheckConfig)
    governance: GovernanceConfig = field(default_factory=GovernanceConfig)

    def contract_path(self) -> Path:
        return self.root / self.contracts

    def decisions_path(self) -> Path:
        return self.root / "air" / "decisions.json"

    def candidates_path(self) -> Path:
        return self.root / "air" / "contract_candidates.json"

    def lockfile_path(self) -> Path:
        return self.root / "air" / "air.lock"


def load_config(project: str | Path = ".") -> AirConfig:
    root = Path(project).resolve()
    config_path = root / "air" / "air.toml"
    if not config_path.exists():
        raise FileNotFoundError(f"AIR config missing: {config_path}")
    data = tomllib.loads(config_path.read_text())
    project_data = data.get("project", {})
    source_data = data.get("source", {})
    targets_data = data.get("targets", {})
    checks_data = data.get("checks", {})
    governance_data = data.get("governance", {})
    business_logic_data = governance_data.get("business_logic", {})

    config = AirConfig(
        root=root,
        project_name=project_data.get("name", "generic-business-app"),
        air_version=project_data.get("air_version", AIR_VERSION),
        contracts=source_data.get("contracts", "air/contracts.air"),
    )
    config.checks = CheckConfig(**{**CheckConfig().__dict__, **checks_data})
    business_logic = GovernanceBusinessLogicConfig(
        paths=list(business_logic_data.get("paths", GovernanceBusinessLogicConfig().paths)),
        exclude=list(business_logic_data.get("exclude", GovernanceBusinessLogicConfig().exclude)),
        require_contract_markers=business_logic_data.get("require_contract_markers", True),
    )
    config.governance = GovernanceConfig(
        require_agent_policy=governance_data.get("require_agent_policy", True),
        block_uncontracted_business_logic=governance_data.get("block_uncontracted_business_logic", True),
        block_similar_contracts=governance_data.get("block_similar_contracts", False),
        similarity_threshold=float(governance_data.get("similarity_threshold", 0.78)),
        require_decision_for_breaking_changes=governance_data.get("require_decision_for_breaking_changes", True),
        require_decision_for_candidates=governance_data.get("require_decision_for_candidates", True),
        business_logic=business_logic,
    )
    config.targets = default_targets()
    for name, target_data in targets_data.items():
        normalized = normalize_target_name(name)
        target = config.targets.get(normalized, TargetConfig(normalized, False, default_target_out(normalized)))
        target.enabled = bool(target_data.get("enabled", target.enabled))
        target.out = target_data.get("out", target.out)
        target.tests = target_data.get("tests", target.tests)
        target.options.update({k: v for k, v in target_data.items() if k not in {"enabled", "out", "tests"}})
        config.targets[normalized] = target
    return config


def default_targets(enabled: bool = True) -> dict[str, TargetConfig]:
    return {name: TargetConfig(name, enabled, default_target_out(name), default_target_tests(name)) for name in ALL_TARGETS}


def default_target_out(name: str) -> str:
    return {
        "typescript": "src/generated/air_ts",
        "react": "src/generated/air_react",
        "python": "src/generated/air_py",
        "php": "src/generated/air_php",
        "sql": "database/generated/air",
        "swift": "ios/generated/air",
        "json_schema": "schemas/generated/air",
    }[name]


def default_target_tests(name: str) -> str | None:
    return "tests/generated/air_py" if name == "python" else None


def normalize_target_name(name: str) -> str:
    return CLI_TARGETS.get(name, name)


def parse_target_list(value: str | None) -> list[str] | None:
    if not value:
        return None
    return [normalize_target_name(part.strip()) for part in value.split(",") if part.strip()]


def default_air_toml(targets: list[str] | None = None) -> str:
    enabled = set(targets or ALL_TARGETS)
    lines = [
        '[project]',
        'name = "generic-business-app"',
        f'air_version = "{AIR_VERSION}"',
        "",
        "[source]",
        'contracts = "air/contracts.air"',
        "",
    ]
    for name in ALL_TARGETS:
        section = "json_schema" if name == "json_schema" else name
        target = TargetConfig(name, name in enabled, default_target_out(name), default_target_tests(name))
        lines.extend([f"[targets.{section}]", f"enabled = {str(target.enabled).lower()}", f'out = "{target.out}"'])
        if target.tests:
            lines.append(f'tests = "{target.tests}"')
        if name == "sql":
            lines.append('dialect = "postgres"')
        lines.append("")
    lines.extend(
        [
            "[checks]",
            "require_examples = true",
            "require_effects = true",
            "require_ensures = true",
            "forbid_exact_duplicate_contracts = true",
            "",
            "[governance]",
            "require_agent_policy = true",
            "block_uncontracted_business_logic = true",
            "block_similar_contracts = false",
            "similarity_threshold = 0.78",
            "require_decision_for_breaking_changes = true",
            "require_decision_for_candidates = true",
            "",
            "[governance.business_logic]",
            'paths = ["src", "app", "lib", "database", "ios"]',
            'exclude = ["src/generated/**", "database/generated/**", "ios/generated/**", "build/**", "node_modules/**", ".venv/**"]',
            "require_contract_markers = true",
            "",
        ]
    )
    return "\n".join(lines)
