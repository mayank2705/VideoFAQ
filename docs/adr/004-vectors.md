# 4. Offer FAISS and pgvector

Accepted for the local implementation.

## Context and decision

Repeated local exact searches benefit from a reusable matrix. A shared service instead needs durable, filterable records. pgvector provides SQL integration. SQLite remains the lower-memory option.

## Consequence

FAISS rebuilds after restart and filter changes. Test pgvector on a disposable host before deployment.

See [architecture](../04-enterprise-architecture.md) and [evidence](../benchmarks.md).
