# SQLite authority

[src/videofaq/storage.py](../../src/videofaq/storage.py)

TranscriptStore owns one connection. _prepare gates schema migrations and foreign keys. atomic joins existing writes or starts BEGIN IMMEDIATE. add writes cues, words, metadata and FTS. _clear_chunks removes dependent vectors and rows. rebuild preserves words. metadata and bump version changes. match streams FTS winners. coverage probes terms. highlight locates exact spans. closest compares normalized cue vectors. _unit packs float32. _chunk rehydrates JSON fields. All other getters bind values and reconstruct records.

**Example**  schema 1 → schema 2 with original cue IDs

**Imports**  .models, array, collections.abc, contextlib, json, math, pathlib, sqlite3. See the [import legend](index.md) for their roles.

**Imported by**  api, indexing, search, stores/faiss, stores/local.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[TranscriptStore L19](../../src/videofaq/storage.py#L19) | `—` | `—` | `—`
[TranscriptStore.__init__ L20](../../src/videofaq/storage.py#L20) | `self, path: str \| Path` | `None` | `sqlite3.connect, self._prepare, self.db.close`
[TranscriptStore.atomic L30](../../src/videofaq/storage.py#L30) | `self` | `inferred` | `@contextmanager, self.db.execute`
[TranscriptStore._prepare L38](../../src/videofaq/storage.py#L38) | `self` | `None` | `self.db.execute, self.db.execute('PRAGMA user_version').fetchone, ValueError, self.atomic`
[TranscriptStore.add L86](../../src/videofaq/storage.py#L86) | `self, document: VideoDocument, segments: Sequence[TranscriptSegment], chunks: Sequence[Chunk], words: dict[int, tuple[WordTimestamp, ...]] \| None=None, *, metadata: dict \| None=None, content_hash: str \| None=None, replace: bool=False` | `None` | `self.atomic, self.db.execute, self.db.executemany, self._add_chunks, self.metadata, self._delete, ValueError, document.model_dump, segment.model_dump, (words or {}).items`
[TranscriptStore.add_chunks L132](../../src/videofaq/storage.py#L132) | `self, chunks: Sequence[Chunk]` | `None` | `self.atomic, self._add_chunks`
[TranscriptStore._add_chunks L136](../../src/videofaq/storage.py#L136) | `self, chunks: Sequence[Chunk]` | `None` | `self.db.execute, json.dumps, ' . '.join`
[TranscriptStore.metadata L159](../../src/videofaq/storage.py#L159) | `self, video_id: str, value: dict \| None=None` | `dict` | `self._video, json.loads, self.atomic, self.db.execute, self.bump, json.dumps`
[TranscriptStore.bump L171](../../src/videofaq/storage.py#L171) | `self` | `inferred` | `self.db.execute`
[TranscriptStore.collection_id L174](../../src/videofaq/storage.py#L174) | `self` | `str` | `self.db.execute`
[TranscriptStore.version L177](../../src/videofaq/storage.py#L177) | `self` | `int` | `self.db.execute`
[TranscriptStore.rebuild L180](../../src/videofaq/storage.py#L180) | `self, video_id: str, chunks: Sequence[Chunk]` | `None` | `self.atomic, self._clear_chunks, self._add_chunks, self.set_indexed, self.bump`
[TranscriptStore.delete L187](../../src/videofaq/storage.py#L187) | `self, video_id: str` | `None` | `self.atomic, self._delete`
[TranscriptStore._delete L191](../../src/videofaq/storage.py#L191) | `self, video_id: str` | `None` | `self._clear_chunks, self.bump, self.db.execute`
[TranscriptStore._clear_chunks L197](../../src/videofaq/storage.py#L197) | `self, video_id: str` | `None` | `self.db.execute`
[TranscriptStore.get_words L208](../../src/videofaq/storage.py#L208) | `self, video_id: str, segment_id: int` | `list[WordTimestamp]` | `self.db.execute, WordTimestamp`
[TranscriptStore.get_video L216](../../src/videofaq/storage.py#L216) | `self, video_id: str` | `VideoDocument \| None` | `self._video, VideoDocument`
[TranscriptStore.videos L220](../../src/videofaq/storage.py#L220) | `self, ids: Sequence[str] \| None=None` | `list[VideoDocument]` | `self.db.execute, VideoDocument, json.dumps, list`
[TranscriptStore.content_hash L231](../../src/videofaq/storage.py#L231) | `self, video_id: str` | `str \| None` | `self._video`
[TranscriptStore.indexed_in L235](../../src/videofaq/storage.py#L235) | `self, video_id: str` | `tuple[str \| None, str \| None]` | `self._video`
[TranscriptStore.set_indexed L240](../../src/videofaq/storage.py#L240) | `self, video_id: str, store: str \| None, model: str \| None` | `None` | `self.atomic, self.db.execute`
[TranscriptStore.has_other_model L247](../../src/videofaq/storage.py#L247) | `self, store: str, model: str` | `bool` | `bool, self.db.execute`
[TranscriptStore.unchunked L256](../../src/videofaq/storage.py#L256) | `self` | `list[str]` | `self.db.execute, rows.fetchall`
[TranscriptStore._video L264](../../src/videofaq/storage.py#L264) | `self, video_id: str` | `sqlite3.Row \| None` | `self.db.execute`
[TranscriptStore.segments L269](../../src/videofaq/storage.py#L269) | `self, video_id: str, segment_ids: Sequence[int] \| None=None` | `list[TranscriptSegment]` | `self.db.execute, TranscriptSegment, json.dumps`
[TranscriptStore.chunks L285](../../src/videofaq/storage.py#L285) | `self, video_id: str` | `list[Chunk]` | `self.db.execute, _chunk`
[TranscriptStore.match L291](../../src/videofaq/storage.py#L291) | `self, expression: str, limit: int, video_ids: Sequence[str] \| None` | `Iterator[tuple[Chunk, float]]` | `self.db.execute, _chunk, json.dumps, list`
[TranscriptStore.coverage L310](../../src/videofaq/storage.py#L310) | `self, terms: Sequence[str], chunk_ids: Sequence[str]` | `dict[str, float]` | `self.db.execute, json.dumps, found.get, list, len`
[TranscriptStore.set_segment_vectors L328](../../src/videofaq/storage.py#L328) | `self, video_id: str, segment_ids: Sequence[int], vectors: Sequence[Sequence[float]], *, reset: bool=True` | `None` | `self.atomic, self.db.executemany, self.db.execute, _unit(vector).tobytes, zip, _unit`
[TranscriptStore.closest L349](../../src/videofaq/storage.py#L349) | `self, chunk: Chunk, target: Sequence[float]` | `tuple[int \| None, float]` | `self.db.execute, _unit, array, sum, json.dumps, zip`
[TranscriptStore.highlight L367](../../src/videofaq/storage.py#L367) | `self, expression: str, chunk_id: str, mark: str` | `str \| None` | `self.db.execute`
[TranscriptStore.close L377](../../src/videofaq/storage.py#L377) | `self` | `None` | `self.db.close`
[_unit L381](../../src/videofaq/storage.py#L381) | `vector: Sequence[float]` | `array` | `math.hypot, array, math.isfinite, ValueError`
[_chunk L391](../../src/videofaq/storage.py#L391) | `row: sqlite3.Row` | `Chunk` | `Chunk, json.loads, row.keys`

## Independent check

Run `python -m pytest tests/test_platform.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Writes serialize. Foreign keys and manual FTS deletion must agree. Coverage makes a query per term. A different SQL backend needs explicit migration and rollback semantics.

**Interview prompt**  Why are nested transactions dangerous here?
