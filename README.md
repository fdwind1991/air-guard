# AIR Guard

AIR Guard is a deterministic contract-governance system for autonomous AI coding agents. It gives agents a compact way to author business contracts, normalizes those contracts into a canonical graph, projects that graph into generated targets, and detects configured drift or hidden-assumption risks through `air guard`.

AIR Guard is not a programming language replacement, not an OpenAI wrapper, not an LLM-dependent generator, and not a claim to understand all business logic in every language.

## Why It Exists

Autonomous coding agents can silently introduce duplicated rules, conflicting contracts, stale generated files, or implementation logic that was never agreed to. AIR Guard makes those boundaries explicit:

- AIR contracts are the source of truth.
- The canonical contract graph is the governance truth.
- Generated files are read-only projections.
- Business implementation must reference AIR contract IDs with `AIR-CONTRACT:` markers.
- Ambiguity creates a human decision gate instead of a hidden default.

## Quickstart

```sh
air init --compact --target typescript,react,python,php,sql,swift,json-schema
air check
air graph
air duplicates
air generate
air generate --check
air guard
air verify
```

## Brownfield Quickstart

```sh
air init --empty
air scan
air candidates
air guard
```

## Compact Contracts

```air
module business.v1

Status = draft | active | archived

Item(id: uuid, status: Status)

approve_item(Item item) -> Item
  pure
  ensures result.status == active
  example active:
    item.id = "11111111-1111-1111-1111-111111111111"
    item.status = draft
    => status = active
```

The compact source is parsed and checked into a canonical graph. Generators and guard logic use the graph, not raw formatting.

## Generated Targets

AIR Guard currently projects the graph to:

- TypeScript types and metadata
- React form metadata
- Python dataclasses, protocols, and generated tests
- PHP DTOs, enums, and interfaces
- Postgres-oriented SQL DDL
- Swift Codable structs, enums, and protocols
- JSON Schema draft 2020-12

Generated files include deterministic headers with graph hash, generator name, and AIR version. No timestamps or absolute paths are emitted.

## Drift And Governance

`air generate --check` fails when generated files are missing, stale, manually modified, or no longer match `air.lock`. `air guard` runs check, graph, duplicates, generated drift checks, conservative implementation scanning, agent policy validation, and decision gate checks.

AIR Guard cannot magically prove full business correctness or fully understand every programming language. It prevents configured classes of drift and hidden assumptions by requiring explicit contracts, contract references, deterministic generation, duplicate detection, candidates, decision records, and CI guard checks.

Guard statuses are:

- `PASS`: deterministic checks found no configured violation.
- `WARN`: non-blocking warnings were found.
- `BLOCK`: deterministic enforcement failed, such as check errors, exact duplicates, unknown markers, or generated drift.
- `NEEDS_USER_DECISION`: AIR found ambiguity or a business decision gate, such as pending candidates or blocking similar contracts.

## Candidate Workflow

`air scan` conservatively scans implementation paths for `AIR-CONTRACT:` markers and business-like terms. It writes pending findings to `air/contract_candidates.json` and never modifies contracts automatically.

`air accept-candidate CAND-0001` appends a minimal skeleton and keeps a human decision requirement when semantics are incomplete.

See `examples/failure_demo/README.md` for the negative-path guard scenario used by the test suite.

## CI Snippet

```sh
python -m pytest
air check
air graph
air duplicates
air generate --check
air guard
air verify
```
