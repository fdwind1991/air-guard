# Drift Prevention

Generated files include deterministic AIR headers or metadata with graph hash, generator name, and AIR version. The lockfile records source hash, graph hash, target outputs, and file hashes.

`air generate --check` regenerates expected artifacts in memory and compares them with disk. It fails on missing, stale, or manually modified generated files, and it also reports a missing or stale `air.lock`.

AIR Guard does not detect every possible repository drift. It checks the configured AIR source, configured generated targets, generated file hashes, and deterministic metadata.
