# 8. Keep a modular monolith

Accepted for the local implementation.

## Context and decision

The library, API and worker need the same schemas and ranking. Splitting services adds independent failure and rollout modes before an observed bottleneck.

## Consequence

Keep dependency boundaries and allow separate worker processes. Split only with evidence.

See [architecture](../04-enterprise-architecture.md) and [evidence](../benchmarks.md).
