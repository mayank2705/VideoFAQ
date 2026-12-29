# SQLite exact cosine

[src/videofaq/stores/local.py](../../../src/videofaq/stores/local.py)

LocalStore captures the transcript connection. upsert normalizes vectors by chunk key. search reads eligible rows in blocks, scores matrix-vector products with lazy NumPy and merges stable winners. delete uses chunk keys. _numpy maps import failures to installation instructions.

**Example**  [1,0,0] compared with [3,4,0] → 0.6

**Imports**  ..models, ..storage, collections.abc, numpy. See the [import legend](../index.md) for their roles.

**Imported by**  stores/faiss, stores/__init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[LocalStore L7](../../../src/videofaq/stores/local.py#L7) | `—` | `—` | `—`
[LocalStore.__init__ L12](../../../src/videofaq/stores/local.py#L12) | `self, store: TranscriptStore` | `None` | `—`
[LocalStore.upsert L16](../../../src/videofaq/stores/local.py#L16) | `self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]` | `None` | `self._store.atomic, self._db.executemany, _unit(vector).tobytes, zip, _unit`
[LocalStore.search L29](../../../src/videofaq/stores/local.py#L29) | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | `_numpy, self._db.execute, np.frombuffer, ','.join, tuple, _unit(vector).tobytes, cursor.fetchmany, any, best.extend, found.append`
[LocalStore.delete L56](../../../src/videofaq/stores/local.py#L56) | `self, chunk_ids: Sequence[str]` | `None` | `self._store.atomic, self._db.executemany`
[_numpy L64](../../../src/videofaq/stores/local.py#L64) | `—` | `inferred` | `RuntimeError`

## Independent check

Run `python -m pytest tests/test_stores.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Exact scans cost O(Pd) plus sorting. Matrix memory stays bounded by a block. FAISS trades RAM for repeated query speed.

**Interview prompt**  Why is stable sorting important for ties?
