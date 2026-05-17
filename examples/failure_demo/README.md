# AIR Guard Failure Demo

This demo is maintained by `tests/test_failure_demo_hardening.py`. It builds a temporary AIR project with:

- a valid compact contract sheet,
- generated target files,
- an implementation file with a valid `AIR-CONTRACT:` marker,
- an implementation file with business-like terms and no marker,
- a pending candidate,
- a manually modified generated TypeScript file,
- a similar record contract with `block_similar_contracts = true`.

The expected guard result is non-zero with `NEEDS_USER_DECISION`, including diagnostics for generated drift, uncontracted business-like code, the pending candidate, and the similar contract decision gate.
