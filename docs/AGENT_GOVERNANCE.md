# Agent Governance

AIR Guard helps prevent agent assumptions by requiring configured business-logic files to reference declared AIR contracts before implementation proceeds. It uses explicit markers and conservative scanning rather than full language understanding:

```ts
// AIR-CONTRACT: business.v1.calculate_discount
```

`air guard` returns:

- `PASS`: deterministic checks found no configured violation.
- `WARN`: safe to continue with non-blocking warnings.
- `BLOCK`: deterministic violation, such as check failure, exact duplicate, unknown marker, stale or manually modified generated file, or stale lockfile.
- `NEEDS_USER_DECISION`: ambiguity or business decision gate, such as pending candidates, uncontracted business-like code, missing/outdated policy, or similar contracts configured as blockers.

The scanner does not prove that code is or is not business logic. It flags likely cases from configured paths, marker references, and reviewable file/line evidence.
