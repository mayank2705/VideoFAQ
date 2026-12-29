# Versioned vector ingestion

[src/videofaq/indexing.py](../../src/videofaq/indexing.py)

identity describes model and preprocessing. signature serializes this deterministically. embedding_key binds the actual width to external payloads. checked rejects invalid vectors. dimension_for reads a durable model registry even after deletion. index_video marks a pending destination, embeds passage batches then local cue windows and commits completion last. Its nested encode uses nonlocal dim to validate later batches.

**Example**  three cues and one chunk → four vectors, sync next time → no work

**Imports**  .config, .embeddings, .storage, .stores, .stores.base, collections.abc, hashlib, json, math. See the [import legend](index.md) for their roles.

**Imported by**  api.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[identity L15](../../src/videofaq/indexing.py#L15) | `provider: Embedder, settings: EmbeddingSettings` | `dict` | `dict, str, getattr`
[signature L28](../../src/videofaq/indexing.py#L28) | `provider: Embedder, settings: EmbeddingSettings` | `str` | `json.dumps, identity`
[embedding_key L32](../../src/videofaq/indexing.py#L32) | `model: str, dimensions: int` | `str` | `hashlib.sha256, f'{model}:{dimensions}'.encode`
[checked L36](../../src/videofaq/indexing.py#L36) | `values: Sequence[float], dimension: int \| None, normalize: bool` | `list[float]` | `list, math.hypot, map, ValueError, len, math.isfinite`
[dimension_for L50](../../src/videofaq/indexing.py#L50) | `store: TranscriptStore, model: str` | `int \| None` | `store.db.execute`
[index_video L58](../../src/videofaq/indexing.py#L58) | `db: TranscriptStore, video_id: str, vectors: VectorStore, embedder: Embedder, settings: EmbeddingSettings` | `bool` | `signature, db.set_indexed, db.metadata, db.chunks, batches, db.segments, meta.get('chunking', {}).get, range, db.indexed_in, dimension_for`
[index_video.encode L75](../../src/videofaq/indexing.py#L75) | `texts` | `inferred` | `embedder.embed_documents, len, ValueError, rows.append, checked`

## Independent check

Run `python -m pytest tests/test_configuration.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

O((P+N)d) vector writes plus inference. Unfinished remote uploads should be retried. Per-content caching would need tenant isolation and a deletion strategy.

**Interview prompt**  Why keep the registry when the last video disappears?
