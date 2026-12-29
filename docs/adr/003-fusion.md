# 3. Use RRF for hybrid candidates

Accepted for the local implementation.

## Context and decision

BM25 and cosine have different ranges. Weighted reciprocal rank combines orders, then line similarity identifies a moment. Dense-only is available for comparison.

## Consequence

Evaluate shortlist recall, timing and missed negatives before changing weights.

See [architecture](../04-enterprise-architecture.md) and [evidence](../benchmarks.md).
