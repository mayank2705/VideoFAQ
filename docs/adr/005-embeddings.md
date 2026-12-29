# 5. Prefer local CPU inference for English

Accepted for the local implementation.

## Context and decision

Cached BGE small delivered strong passage recall on synthetic paraphrases. A hosted API moves compute and text off-device and introduces cost and availability risks.

## Consequence

Expose injection, version the index and test multilingual alternatives separately.

See [architecture](../04-enterprise-architecture.md) and [evidence](../benchmarks.md).
