# 1. Keep SQLite for authoritative cues

Accepted for the local implementation.

## Context and decision

A local file supplies transactions, FTS and portable offline setup. PostgreSQL would add a service and migrations. Adopt it when measured write contention or multi-host tenancy requires coordination.

## Consequence

Back up before upgrades and retain the per-thread connection rule.

See [architecture](../04-enterprise-architecture.md) and [evidence](../benchmarks.md).
