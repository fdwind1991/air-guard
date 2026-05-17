"""React form metadata projection."""

from __future__ import annotations

import json
from typing import Any

from air_guard.targets.base import GeneratedFile, TargetGenerator, records, type_name


class ReactGenerator(TargetGenerator):
    target_name = "react"
    supported_contract_kinds = ("record", "enum")
    enforcement_levels = ("runtime", "documentation_only")

    def render(self, graph: dict[str, Any], out: str, tests: str | None = None) -> list[GeneratedFile]:
        metadata = {
            record["name"]: {
                "contractId": record["contract_id"],
                "fields": [
                    {
                        "name": field["name"],
                        "type": type_name(field["type"]),
                        "constraints": field.get("constraints", []),
                    }
                    for field in record["fields"]
                ],
            }
            for record in records(graph)
        }
        content = self.header(graph, "//") + "export const AIR_FORM_METADATA = " + json.dumps(metadata, sort_keys=True, indent=2) + " as const;\n"
        return [GeneratedFile(f"{out}/contracts.forms.ts", content)]
