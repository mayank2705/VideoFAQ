# 9. Make asynchronous delivery opt-in

Accepted for the local implementation.

## Context and decision

Synchronous calls are easiest for local reproducibility. A lease-based job table offloads durable work without a broker.

## Consequence

Worker crashes imply at-least-once attempts. Keep keyed deduplication and switch to a broker for distributed scheduling.

See [architecture](../04-enterprise-architecture.md) and [evidence](../benchmarks.md).
