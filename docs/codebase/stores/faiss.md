# Exact FAISS cache

[src/videofaq/stores/faiss.py](../../../src/videofaq/stores/faiss.py)

FaissStore inherits LocalStore writes and lifecycle. search builds a filtered FlatIP index and parallel row ID list. SQLite total_changes and data_version catch same-connection and other-connection changes. Reopen reconstructs from SQLite.

**Example**  same scope twice → index reused

**Imports**  ..models, ..storage, .local, collections.abc, faiss, json. See the [import legend](../index.md) for their roles.

**Imported by**  api.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[FaissStore L11](../../../src/videofaq/stores/faiss.py#L11) | `—` | `LocalStore` | `—`
[FaissStore.search L16](../../../src/videofaq/stores/faiss.py#L16) | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | `_numpy, len, self._index.search, json.dumps, faiss.IndexFlatIP, self._db.execute, np.asarray, min, RuntimeError, list`

## Independent check

Run `python -m pytest tests/test_stores.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

O(Pd) memory and exact scoring. Never post-filter a global top-k for permissions. An approximate index requires recall tests.

**Interview prompt**  Why use two invalidation counters?
