# Architecture

AIR Guard runs a deterministic governance pipeline:

`compact source -> AST -> semantic checker -> canonical graph -> duplicates -> breaking changes -> target projections -> lockfile -> guard`.

The canonical graph is the source of truth after parsing and validation. Compact AIR source is the authoring layer. Generated code is only a projection layer. The guard is the enforcement layer for autonomous agents.
