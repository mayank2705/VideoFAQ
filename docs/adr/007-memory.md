# 7. Separate history and checkpoints

Accepted for the local implementation.

## Context and decision

SQLite persists a small number of questions locally. A checkpointer persists execution state. Redis would require eviction, isolation, backups and a second operational service.

## Consequence

Use authenticated session and thread IDs. Never use cached results as permission checks.

See [architecture](../04-enterprise-architecture.md) and [evidence](../benchmarks.md).
