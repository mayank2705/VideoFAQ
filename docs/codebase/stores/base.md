# Store boundary

[src/videofaq/stores/base.py](../../../src/videofaq/stores/base.py)

VectorStore names the destination and specifies upsert, scoped nearest search and deletion. batches yields bounded slices and allows adapters to implement network limits. No SDK or database is instantiated here.

**Example**  five items with size two → slices 2,2,1

**Imports**  ..models, collections.abc, typing. See the [import legend](../index.md) for their roles.

**Imported by**  indexing, stores/azure, stores/chroma, stores/qdrant, stores/__init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[VectorStore L7](../../../src/videofaq/stores/base.py#L7) | `name: str` | `Protocol` | `—`
[VectorStore.upsert L11](../../../src/videofaq/stores/base.py#L11) | `self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]` | `None` | `—`
[VectorStore.search L16](../../../src/videofaq/stores/base.py#L16) | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | `—`
[VectorStore.delete L21](../../../src/videofaq/stores/base.py#L21) | `self, chunk_ids: Sequence[str]` | `None` | `—`
[batches L25](../../../src/videofaq/stores/base.py#L25) | `items: Sequence, size: int` | `Iterator[Sequence]` | `range, len`

## Independent check

Run `python -m pytest tests/test_stores.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Slicing copies a batch. Iterator batching could stream even larger inputs. Shape alone cannot verify a backend honors filters.

**Interview prompt**  Why test both empty and absent filters?
