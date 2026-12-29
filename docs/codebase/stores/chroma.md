# Chroma transport

[src/videofaq/stores/chroma.py](../../../src/videofaq/stores/chroma.py)

ChromaStore selects a cosine collection and disables automatic embedding. _metadata provides flat filter keys and a complete serialized chunk. upsert batches, search converts distances and delete removes IDs.

**Example**  distance 0.4 → similarity 0.6

**Imports**  ..models, .base, collections.abc, json. See the [import legend](../index.md) for their roles.

**Imported by**  stores/__init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[ChromaStore L8](../../../src/videofaq/stores/chroma.py#L8) | `—` | `—` | `—`
[ChromaStore.__init__ L11](../../../src/videofaq/stores/chroma.py#L11) | `self, client, collection: str='videofaq'` | `None` | `client.get_or_create_collection`
[ChromaStore.upsert L17](../../../src/videofaq/stores/chroma.py#L17) | `self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]` | `None` | `batches, list, self.collection.upsert, zip, _metadata`
[ChromaStore.search L28](../../../src/videofaq/stores/chroma.py#L28) | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | `self.collection.query, Chunk.model_validate_json, zip, list`
[ChromaStore.delete L46](../../../src/videofaq/stores/chroma.py#L46) | `self, chunk_ids: Sequence[str]` | `None` | `self.collection.delete, list`
[_metadata L51](../../../src/videofaq/stores/chroma.py#L51) | `chunk: Chunk` | `dict` | `', '.join, json.dumps, chunk.model_dump, flat.items`

## Independent check

Run `python -m pytest tests/test_stores.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Serialization duplicates text. Existing collection distance must match. Local SQLite is simpler for one user.

**Interview prompt**  Why persist both JSON and filter fields?
