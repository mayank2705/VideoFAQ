# PostgreSQL vector transport

[src/videofaq/stores/pgvector.py](../../../src/videofaq/stores/pgvector.py)

PgVectorStore wraps a psycopg connection. _run separates identifier composition from bound values. _exists checks catalog state. upsert creates the extension and table when necessary. _literal formats floats. search converts cosine distance and forces exact filtered ordering. delete binds an array of IDs.

**Example**  distance 0.2 → cosine 0.8

**Imports**  ..models, collections.abc, json, psycopg. See the [import legend](../index.md) for their roles.

**Imported by**  stores/__init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[PgVectorStore L7](../../../src/videofaq/stores/pgvector.py#L7) | `—` | `—` | `—`
[PgVectorStore.__init__ L16](../../../src/videofaq/stores/pgvector.py#L16) | `self, connection, table: str='videofaq_chunks'` | `None` | `sql.Identifier`
[PgVectorStore._run L23](../../../src/videofaq/stores/pgvector.py#L23) | `self, statement: str, values=None, *, many: bool=False, **parts` | `inferred` | `sql.SQL(statement).format, self.connection.cursor, cursor.executemany, cursor.execute, sql.SQL`
[PgVectorStore._exists L34](../../../src/videofaq/stores/pgvector.py#L34) | `self` | `bool` | `self.table.as_string, self._run`
[PgVectorStore.upsert L38](../../../src/videofaq/stores/pgvector.py#L38) | `self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]` | `None` | `self.connection.transaction, self._run, list, json.dumps, _literal, zip, self._exists, chunk.model_dump, sql.Literal, len`
[PgVectorStore.search L85](../../../src/videofaq/stores/pgvector.py#L85) | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | `self.connection.transaction, self._exists, Chunk.model_validate, float, self._run, _literal, list`
[PgVectorStore.delete L111](../../../src/videofaq/stores/pgvector.py#L111) | `self, chunk_ids: Sequence[str]` | `None` | `self.connection.transaction, self._exists, self._run, list`
[_literal L119](../../../src/videofaq/stores/pgvector.py#L119) | `vector: Sequence[float]` | `str` | `','.join, map`

## Independent check

Run `python -m pytest tests/test_stores.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Exact queries scan eligible rows. HNSW can trade recall for speed. Avoid uncommitted outer transactions and use least-privilege schema setup.

**Interview prompt**  Why can an ANN filter miss relevant allowed records?
