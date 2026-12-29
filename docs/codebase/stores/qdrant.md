# Qdrant transport

[src/videofaq/stores/qdrant.py](../../../src/videofaq/stores/qdrant.py)

QdrantStore accepts an external client and collection. upsert creates a cosine collection and video keyword index, converts chunk keys into UUIDs and waits for writes. search uses MatchAny for a video filter and reconstructs payloads. delete converts IDs the same way.

**Example**  hex key → UUID point → original Chunk

**Imports**  ..models, .base, collections.abc, qdrant_client, uuid. See the [import legend](../index.md) for their roles.

**Imported by**  stores/__init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[QdrantStore L8](../../../src/videofaq/stores/qdrant.py#L8) | `—` | `—` | `—`
[QdrantStore.__init__ L11](../../../src/videofaq/stores/qdrant.py#L11) | `self, client, collection: str='videofaq'` | `None` | `—`
[QdrantStore.upsert L16](../../../src/videofaq/stores/qdrant.py#L16) | `self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]` | `None` | `batches, models.PointStruct, self.client.collection_exists, self.client.create_collection, self.client.create_payload_index, self.client.upsert, zip, list, str, models.VectorParams`
[QdrantStore.search L44](../../../src/videofaq/stores/qdrant.py#L44) | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | `self.client.query_points, self.client.collection_exists, models.MatchAny, models.Filter, list, Chunk.model_validate, models.FieldCondition`
[QdrantStore.delete L66](../../../src/videofaq/stores/qdrant.py#L66) | `self, chunk_ids: Sequence[str]` | `None` | `self.client.collection_exists, self.client.delete, str, UUID`

## Independent check

Run `python -m pytest tests/test_stores.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Network round trips and indexing depend on deployment. In-memory clients lack effective payload indexing. Keep clients caller-owned.

**Interview prompt**  Which identity changes require a new collection?
