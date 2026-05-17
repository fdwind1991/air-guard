# Duplicate Detection

Exact duplicates are errors. Similar duplicates are warnings by default and can become decision gates when configured as blockers.

Similarity uses deterministic heuristics only: normalized name similarity, field overlap, type overlap, enum value overlap, function parameter shape, return type, effects, constraints, and examples. AIR Guard does not claim certainty; similar findings require human review when configured.

Known exceptions are recorded in `air/decisions.json`. Accepted similar pairs are still reported so reviewers can see the intentional overlap.
