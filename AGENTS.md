# AIR Guard Repository Agent Instructions

AIR Guard is deterministic. The contract graph is the central product; compact AIR syntax is only the authoring format.

- Do not add LLM dependencies to core enforcement.
- Do not add hidden business assumptions.
- Do not make generated artifacts source of truth.
- Do not hand-edit generated golden outputs without updating tests.
- Do not add or change AIR syntax without updating `docs/LANGUAGE_SPEC.md` and parser tests.
- Do not change graph shape without updating `docs/CONTRACT_GRAPH.md` and golden graph tests.
- Do not change duplicate detection without updating `docs/DUPLICATE_DETECTION.md` and tests.
- Do not change governance behavior without updating `docs/AGENT_GOVERNANCE.md` and tests.
- Always run `python -m pytest` after parser, checker, generator, or governance changes.
- Generated files must include source hash or graph hash and generator metadata.
- Avoid silent fallback behavior.
- Prefer explicit diagnostics.
- Business assumptions must be represented as human decision gates, not hidden defaults.

Generated files are read-only projections. AIR contracts and the canonical graph are the governance truth.
