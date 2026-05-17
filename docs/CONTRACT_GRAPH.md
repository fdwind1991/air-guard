# Contract Graph

The canonical graph has schema version `0.1` and contains sorted contracts, sorted edges, source hash, graph hash, semantic hashes, dependencies, and source locations.

Contract IDs use `module.DeclarationName`, for example `business.v1.Customer` or `business.v1.calculate_discount`.

Semantic hashes are based on normalized contract content and ignore irrelevant source whitespace covered by the parser. Source hash tracks exact source text. Graph hash tracks the deterministic semantic graph shape and excludes source-location paths.
