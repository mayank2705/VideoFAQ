# Collection lifecycle

[src/videofaq/api.py](../../src/videofaq/api.py)

VideoFAQ is a facade. __init__ resolves settings and validates injected strategies before opening TranscriptStore. _speech_provider memoizes the selected adapter. ingest_transcript and ingest_media create the same validated records. get_transcript reads timed cues directly from SQLite so overlapping chunks never duplicate lines in the transcript. _save controls replacement and local rollback. _index delegates batching while _unindex handles external lifecycle. sync skips completed destinations. _scope intersects IDs before reads. search validates options, caches only query embeddings, calls search or an injected retriever and optionally reranks. ask delegates evidence validation. plan_reindex compares metadata. reindex rebuilds from original cues. close releases owned resources.

**Example**  search('gateway') → launch#2 after ingest

**Imports**  .answers, .chunking, .config, .embeddings, .indexing, .media, .models, .retrieval, .search, .storage, .stores, .stores.faiss, .subtitles, .text, __future__, collections, collections.abc, contextlib, hashlib, math, pathlib, time, types, typing. See the [import legend](index.md) for their roles.

**Imported by**  answers, cli, jobs, service, workflow, __init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[VideoFAQ L45](../../src/videofaq/api.py#L45) | `—` | `—` | `—`
[VideoFAQ.__init__ L52](../../src/videofaq/api.py#L52) | `self, database_path: str \| Path='video.db', *, embedder: Embedder \| None=None, store: VectorStore \| None=None, chunking: ChunkSettings \| None=None, config: Settings \| None=None, retrieval_mode: Mode \| None=None, embedding_provider: Literal['local', 'openai'] \| None=None, transcriber: Transcriber \| None=None, chunker: Chunker \| None=None, token_count: Callable[[str], int] \| None=None, retriever: Retriever \| None=None, reranker: Reranker \| None=None, authorized_video_ids: Sequence[str] \| None=None, answer_provider: AnswerProvider \| None=None, memory: Memory \| None=None, vector_backend: Literal['sqlite', 'faiss'] \| None=None` | `None` | `(config or Settings()).model_dump, Settings.model_validate, _ids, OrderedDict, self.validate_config, TranscriptStore, chunking.model_dump, FastEmbedder, OpenAIEmbedder, ValueError`
[VideoFAQ.validate_config L130](../../src/videofaq/api.py#L130) | `self` | `bool` | `ValueError, any, isinstance, obj.name.strip, callable, getattr, type`
[VideoFAQ.get_config L160](../../src/videofaq/api.py#L160) | `self` | `dict` | `self._config.model_dump, data['answers'].pop, data['embedding'].update, type, identity`
[VideoFAQ.get_capabilities L175](../../src/videofaq/api.py#L175) | `self` | `dict` | `type`
[VideoFAQ.get_index_info L186](../../src/videofaq/api.py#L186) | `self` | `dict` | `self.videos, self._store.indexed_in, self._store.version, self._store.metadata, self._store.content_hash, dest.split`
[VideoFAQ.plan_reindex L201](../../src/videofaq/api.py#L201) | `self` | `dict[str, list[str]]` | `self.videos, self._store.metadata, self._store.indexed_in, any, meta.get, changes.append, self._metadata().items, signature, old.get, s.model_dump().items`
[VideoFAQ._metadata L234](../../src/videofaq/api.py#L234) | `self` | `dict` | `self._chunking.model_dump, getattr, signature`
[VideoFAQ._chunks L245](../../src/videofaq/api.py#L245) | `self, doc, segments` | `inferred` | `build_chunks`
[VideoFAQ._speech_provider L255](../../src/videofaq/api.py#L255) | `self` | `inferred` | `OpenAIWhisper, SpeechSettings, FasterWhisper`
[VideoFAQ.ingest_transcript L271](../../src/videofaq/api.py#L271) | `self, path: str \| Path, video_id: str, *, title: str \| None=None, language: str \| None='en', source_url: str \| None=None, replace: bool=False` | `VideoDocument` | `Path, VideoDocument, _file_hash, parse_transcript, self._save, self._store.indexed_in, self._store.metadata, all, ValueError, self.get_video`
[VideoFAQ.ingest_media L310](../../src/videofaq/api.py#L310) | `self, path: str \| Path, *, video_id: str \| None=None, transcriber: Transcriber \| None=None, language: str \| None \| object=_DEFAULT, word_timestamps: bool \| None=None, source_url: str \| None=None, replace: bool=False` | `IngestReport` | `Path, media_files, root.is_dir, IngestReport, ValueError, self._speech_provider, getattr, isinstance, type, file.relative_to(root).as_posix`
[VideoFAQ.sync L419](../../src/videofaq/api.py#L419) | `self` | `list[str]` | `ValueError, self.videos, self._index`
[VideoFAQ.delete_video L429](../../src/videofaq/api.py#L429) | `self, video_id: str` | `bool` | `self._unindex, self._store.delete, self.get_video`
[VideoFAQ.videos L437](../../src/videofaq/api.py#L437) | `self` | `list[VideoDocument]` | `self._store.videos`
[VideoFAQ.get_video L442](../../src/videofaq/api.py#L442) | `self, video_id: str` | `VideoDocument \| None` | `self._scope, self._store.get_video`
[VideoFAQ.get_transcript L445](../../src/videofaq/api.py#L445) | `self, video_id: str` | `list[TranscriptSegment]` | `self._scope, self._store.segments`
[VideoFAQ.get_chunks L454](../../src/videofaq/api.py#L454) | `self, video_id: str` | `list[Chunk]` | `self._scope, self._store.chunks`
[VideoFAQ.get_words L458](../../src/videofaq/api.py#L458) | `self, video_id: str, segment_id: int` | `list[WordTimestamp]` | `self._scope, self._store.get_words`
[VideoFAQ.search L466](../../src/videofaq/api.py#L466) | `self, query: str, top_k: int \| None=None, *, video_ids: Sequence[str] \| None=None, min_similarity: float \| None=None, mode: Mode \| None=None, explain: bool=False, language: str \| None=None, speaker: str \| None=None` | `list[SearchResult] \| ExplainedResults` | `perf_counter, QuerySettings.model_validate, self._scope, set, ExplainedResults, ValueError, isinstance, max, list, sorted`
[VideoFAQ._scope L619](../../src/videofaq/api.py#L619) | `self, video_ids` | `inferred` | `_ids`
[VideoFAQ.ask L625](../../src/videofaq/api.py#L625) | `self, question: str, *, session_id: str \| None=None, video_ids: Sequence[str] \| None=None` | `Answer` | `answer, self._scope`
[VideoFAQ.reindex L642](../../src/videofaq/api.py#L642) | `self, progress: Callable[[str, int, int], None] \| None=None` | `list[str]` | `self.videos, any, ValueError, self._store.atomic, enumerate, self._store.metadata, self._store.rebuild, self._index, isinstance, self._chunks`
[VideoFAQ._save L669](../../src/videofaq/api.py#L669) | `self, document: VideoDocument, segments: list[TranscriptSegment], content_hash: str, words: dict[int, tuple[WordTimestamp, ...]] \| None=None, *, replace: bool, speech: dict \| None=None` | `None` | `self._chunks, ValueError, isinstance, self._store.add, self._index, self._scope, self._store.atomic, nullcontext, self._unindex, self._metadata`
[VideoFAQ._index L697](../../src/videofaq/api.py#L697) | `self, video_id: str` | `bool` | `self._store.metadata, meta.get, ValueError, index_video, signature, isinstance, self._store.atomic, nullcontext`
[VideoFAQ._unindex L720](../../src/videofaq/api.py#L720) | `self, video_id: str` | `None` | `self._store.indexed_in, self._vectors.delete, self._store.set_indexed, ValueError, self._store.chunks`
[VideoFAQ.close L732](../../src/videofaq/api.py#L732) | `self` | `None` | `self._cache.clear, self._store.close, isinstance, self._embedder._engine.close, vars`
[VideoFAQ.__enter__ L742](../../src/videofaq/api.py#L742) | `self` | `Self` | `—`
[VideoFAQ.__exit__ L745](../../src/videofaq/api.py#L745) | `self, exc_type: type[BaseException] \| None, exc: BaseException \| None, tb: TracebackType \| None` | `None` | `self.close`
[_ids L754](../../src/videofaq/api.py#L754) | `values: Sequence[str] \| None` | `list[str] \| None` | `list, isinstance, any, ValueError, dict.fromkeys, v.strip`
[_file_hash L764](../../src/videofaq/api.py#L764) | `path: Path` | `str` | `path.open, hashlib.file_digest(file, 'sha256').hexdigest, hashlib.file_digest`

## Independent check

Run `python -m pytest tests/test_configuration.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

One database connection per instance. Coordinating external writes in a single SQLite transaction cannot guarantee remote rollback. An outbox could reconcile them.

**Interview prompt**  Why does an identical replacement need a destination check?
