# Current codebase analysis

The reviewed revision was the **working tree**, including 20 modified tracked files, new benchmarks, passages, embeddings, vector adapters and tests. Nothing staged. The previous commit used full-scan cue intersection. The default at inspection was already FTS5. Milestone numbers in DEVELOPMENT_STATE.md describe repository history, while the progress log follows the requested engineering sequence. The inventory below freezes signatures before any source edits. The [module guides](codebase/index.md) describe the resulting implementation.

## Findings at inspection

Path | Purpose and runtime operations | Risks and recommended action
---|---|---
src/videofaq/__init__.py, stores/__init__.py | Export classes and protocols at import. No engines or SQL. | Import time couples the package to every adapter module. Keep SDK imports local and test in a fresh process.
src/videofaq/api.py | Coordinate parsing, SQLite add, vector upsert and line indexing. No generation. | Constructor backfills missing chunks. Failed backfills could leave the connection open. A changed media model was ignored on hash match. Record configuration and close on errors.
src/videofaq/models.py | Pydantic immutable intervals, links and results | URL formatting does not check host safety. Never fetch a supplied URL automatically. IngestReport's nested mapping is mutable.
src/videofaq/subtitles.py | Read and clean whole UTF-8 tracks | Linear memory, error strings can contain a cue. Stream for long tracks and redact reports.
src/videofaq/media.py | Sorted recursive discovery, lazy local speech adapters | Entire result materialized. Synchronous decode and transcription block the caller. Directory traversal, hashes and VAD need limits. Test silence and delayed generator exceptions.
src/videofaq/chunking.py | Sorted groups, overlap and TF/IDF-like descriptive keywords | Recounts words per growing group and rebuilds repeated strings. Bound groups and profile before optimizing. Keywords do not constitute TF-IDF retrieval.
src/videofaq/text.py | English stopwords and case folding | Python regex word extraction splits Indic marks. Preserve combining marks in both query and FTS.
src/videofaq/search.py | BM25 order, optional RRF and best line scoring | Full database order depends on candidate cap. Closest window may be a neighboring line. Explain score components and measure cue error.
src/videofaq/storage.py | Schema, JSON, FTS, foreign keys and float arrays | OR predicates on segment IDs can scan a video. One query per term for coverage and repeated cue queries. Schema v1 tracks name only. Add versioned metadata and atomic writes.
src/videofaq/embeddings.py | Lazy FastEmbed document and query calls | No revision, shape or NaN checks. Batch of 16 inside provider still returns all vectors. Bound outer batches too.
src/videofaq/stores/base.py, local.py | Protocol, batch slicing, SQLite + NumPy cosine | Full scan, fetchall, joined blob and full sort. Stream and retain global winners.
src/videofaq/stores/azure.py, qdrant.py, chroma.py, pgvector.py | SDK-specific filtered search, upsert and delete. Full passage copies leave SQLite. | No distributed rollback. Collection names alone cannot distinguish installations. Scope before scoring and dedicate collections per tenant and model.
src/videofaq/cli.py | Synchronous argparse dispatch, prints transcripts | No authentication. Errors may expose private paths. Avoid shared logs.
examples/demo.py, media.py | Exercise restart and speech | Demo temporary files need write access. Media requires optional weights.
benchmarks/run.py, english.json | 50 labelled cases, passage overlap and near-start tests | Development set used for tuning. No independent cue metrics or cost. Test negatives separately.
tests/test_videofaq.py, test_cli.py, test_media.py | Models, parser, local files, fake engines and CLI | Mocked speech cannot establish recognition accuracy.
tests/conftest.py, test_search.py, test_stores.py, fake_azure.py | Concept vectors, lifecycle and store contract | Optional dependencies silently reduce coverage. Distinguish Azure imitation and live deployment.
pyproject.toml, .github/workflows/ci.yml | Hatchling, Python ≥3.11, CLI entry point, OS matrix and service tests | Existing .venv lacked NumPy despite dev extra. Reinstall into a fresh environment for verification.
README.md, docs/usage.md, SECURITY.md, ROADMAP.md, CHANGELOG.md, CONTRIBUTING.md | User and contributor contracts | “Always returns” overstated lexical behavior. Written answers were planned. Treat search thresholds as local calibration only.

No redundant LLM calls, agents, async code, or unconditional heavy dependency were present. No demonstrably dead public entry point found. Azure defines semantic fields but never invokes semantic ranking. Similar list conversion, vector normalization and SDK imports repeat across adapters for different wire formats. No application-wide exception recovery, principal identity, tenant isolation, durable jobs, bounded sessions, quota or audit trail. The primary source of inconsistency is a separate commit for each upload stage. Replacement can remove a remote copy before its successor succeeds. Old stores remain populated after switching.

Baseline Windows Python 3.11.18. Initial temporary-directory permissions resulted in 16 passes, 17 skips and 29 setup errors. Rerun with writable temporary storage had 44 passes and 17 skips. With NumPy 2.4.6, 48 passed and 13 skipped for optional stores. Development BM25 first/top five/near were 100/100/100% on 19 keywords and 32/56/20% on 25 paraphrases. Five of six negatives were empty. See [verification](IMPLEMENTATION_PROGRESS.md) for later runs.

## Inspected workspace

Snapshot before edits, branch feat/search-core, HEAD 32f1d49 plus local changes. File fingerprints below are SHA-256 prefixes of LF-normalized UTF-8. Line anchors refer to this working tree, **not** the commit alone. Search by symbol after edits. Callers are static candidates matched by final name (including mocks and overloads). Decorators, callbacks, imports and SDK dispatch can add runtime edges. SQL column records direct calls. None of these functions calls an LLM. A dash means absent or no explicit annotation.

## benchmarks/run.py · 2d665725df33

Classes —. Internal imports —. Standard and external imports argparse, json, pathlib, tempfile, videofaq.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`transcript L18–28` | `sentences: list[dict]` | `tuple[str, list[tuple[float, float]]]` | `'\n\n'.join, _stamp, blocks.append, enumerate, len, round, sentence['text'].split, times.append` | `run.main` | — | — | —
`_stamp L31–35` | `seconds: float` | `str` | `round` | `run.transcript` | — | — | —
`evaluate L38–68` | `faq: VideoFAQ, questions: list[dict], times: dict, verbose=False` | `dict` | `abs, any, bool, faq.search, len, max, print, totals.setdefault` | `run.main` | — | — | —
`main L71–94` | — | `None` | `DATA.read_text, FastEmbedder, Path, TemporaryDirectory, VideoFAQ, argparse.ArgumentParser, data['videos'].items, evaluate, faq.ingest_transcript, json.loads, parser.add_argument, parser.parse_args, path.write_text, print, totals.items, transcript` | `test_cli.test_cli, test_media.test_cli_missing_provider, test_media.test_faster_whisper_cli` | — | `FastEmbedder` | —

## examples/demo.py · 5286f85851f3

Classes —. Internal imports —. Standard and external imports pathlib, tempfile, videofaq.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`main L9–19` | — | `None` | `Path, TemporaryDirectory, VideoFAQ, print, rag.ingest_transcript, rag.search` | `test_cli.test_cli, test_media.test_cli_missing_provider, test_media.test_faster_whisper_cli` | — | — | —

## examples/media.py · 06b6d512923a

Classes —. Internal imports —. Standard and external imports argparse, pathlib, videofaq.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`main L9–23` | — | `None` | `VideoFAQ, argparse.ArgumentParser, parser.add_argument, parser.parse_args, print, rag.get_words, rag.ingest_media, rag.search, report.failed.items` | `test_cli.test_cli, test_media.test_cli_missing_provider, test_media.test_faster_whisper_cli` | — | — | —

## src/videofaq/__init__.py · 730d685e47e8

Classes —. Internal imports .api, .chunking, .embeddings, .media, .models, .stores. Standard and external imports —.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---

## src/videofaq/api.py · f65ad303109a

Classes VideoFAQ. Internal imports .chunking, .embeddings, .media, .models, .search, .storage, .stores, .subtitles. Standard and external imports hashlib, collections.abc, pathlib, types, typing.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`VideoFAQ.__init__ L31–55` | `self, database_path: str \| Path='video.db', *, embedder: Embedder \| None=None, store: VectorStore \| None=None, chunking: ChunkSettings \| None=None` | — | `ChunkSettings, LocalStore, TranscriptStore, ValueError, build_chunks, self._store.add_chunks, self._store.get_video, self._store.segments, self._store.unchunked` | `cli.main, demo.main, media.main, run.main, test_media.test_bad_inputs, test_media.test_directory_continues_and_resumes, test_media.test_directory_search_and_reopen, test_media.test_faster_whisper_cli, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper, test_media.test_silent_recording, test_search.test_changed_model_needs_sync, test_search.test_limits_and_filter, test_search.test_newer_database_is_refused, test_search.test_other_store_is_protected, test_search.test_partial_upload_is_cleaned_up, test_search.test_questions, test_search.test_result_from_a_shared_store, test_stores.test_azure_rejection_can_be_retried, test_stores.test_video_lifecycle, test_videofaq.test_accents_and_symbols, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic, test_videofaq.test_markup_and_speakers, test_videofaq.test_retrieval` | — | — | `ValueError`
`VideoFAQ.ingest_transcript L57–78` | `self, path: str \| Path, video_id: str, *, title: str \| None=None, language: str \| None='en', source_url: str \| None=None, replace: bool=False` | `VideoDocument` | `Path, VideoDocument, _file_hash, parse_transcript, self._save` | `cli._run, demo.main, run.main, test_search.test_changed_model_needs_sync, test_search.test_limits_and_filter, test_search.test_other_store_is_protected, test_search.test_partial_upload_is_cleaned_up, test_search.test_questions, test_search.test_result_from_a_shared_store, test_stores.test_azure_rejection_can_be_retried, test_stores.test_video_lifecycle, test_videofaq.test_accents_and_symbols, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic, test_videofaq.test_markup_and_speakers, test_videofaq.test_retrieval` | — | — | —
`VideoFAQ.ingest_media L80–157` | `self, path: str \| Path, *, video_id: str \| None=None, transcriber: Transcriber \| None=None, language: str \| None='en', word_timestamps: bool=False, source_url: str \| None=None, replace: bool=False` | `IngestReport` | `FasterWhisper, IngestReport, Path, RuntimeError, TranscriptSegment, ValueError, VideoDocument, _file_hash, enumerate, file.relative_to, file.relative_to(root).as_posix, imported.append, media_files, provider.transcribe, root.is_dir, self._index, self._save, self._store.content_hash, self.get_video, skipped.append, str, video_id.strip` | `cli._run, media.main, test_media.test_bad_inputs, test_media.test_directory_continues_and_resumes, test_media.test_directory_search_and_reopen, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper, test_media.test_silent_recording` | — | — | `Exception, RuntimeError, ValueError`
`VideoFAQ.sync L159–167` | `self` | `list[str]` | `ValueError, self._index, self.videos` | `cli._run, test_search.test_changed_model_needs_sync, test_stores.test_azure_rejection_can_be_retried, test_stores.test_video_lifecycle` | — | — | `ValueError`
`VideoFAQ.delete_video L169–175` | `self, video_id: str` | `bool` | `self._store.delete, self._unindex, self.get_video` | `cli._run, test_search.test_other_store_is_protected, test_search.test_partial_upload_is_cleaned_up, test_stores.test_video_lifecycle` | — | — | —
`VideoFAQ.videos L177–178` | `self` | `list[VideoDocument]` | `self._store.videos` | `api.VideoFAQ.sync, api.VideoFAQ.videos, cli._run` | — | — | —
`VideoFAQ.get_video L180–181` | `self, video_id: str` | `VideoDocument \| None` | `self._store.get_video` | `api.VideoFAQ.__init__, api.VideoFAQ.delete_video, api.VideoFAQ.get_video, api.VideoFAQ.ingest_media, test_media.test_directory_search_and_reopen, test_stores.test_azure_rejection_can_be_retried, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic` | — | — | —
`VideoFAQ.get_chunks L183–185` | `self, video_id: str` | `list[Chunk]` | `self._store.chunks` | `test_media.test_silent_recording, test_videofaq.test_markup_and_speakers` | — | — | —
`VideoFAQ.get_words L187–189` | `self, video_id: str, segment_id: int` | `list[WordTimestamp]` | `self._store.get_words` | `api.VideoFAQ.get_words, media.main, test_media.test_directory_search_and_reopen, test_media.test_faster_whisper_cli, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper` | — | — | —
`VideoFAQ.search L191–216` | `self, query: str, top_k: int=5, *, video_ids: Sequence[str] \| None=None, min_similarity: float=0` | `list[SearchResult]` | `ValueError, search, self._store.has_other_model` | `api.VideoFAQ.search, azure.AzureAISearchStore.search, cli._run, demo.main, media.main, run.evaluate, search.search, test_media.test_directory_continues_and_resumes, test_media.test_directory_search_and_reopen, test_media.test_faster_whisper_cli, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper, test_media.test_silent_recording, test_search.test_changed_model_needs_sync, test_search.test_limits_and_filter, test_search.test_other_store_is_protected, test_search.test_questions, test_search.test_result_from_a_shared_store, test_stores.test_contract, test_stores.test_many_passages, test_stores.test_video_lifecycle, test_videofaq.test_accents_and_symbols, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic, test_videofaq.test_markup_and_speakers, test_videofaq.test_retrieval` | — | — | `ValueError`
`VideoFAQ._save L218–238` | `self, document: VideoDocument, segments: list[TranscriptSegment], content_hash: str, words: dict[int, tuple[WordTimestamp, ...]] \| None=None, *, replace: bool` | `None` | `build_chunks, self._index, self._store.add, self._unindex` | `api.VideoFAQ.ingest_media, api.VideoFAQ.ingest_transcript` | — | — | —
`VideoFAQ._index L240–264` | `self, video_id: str` | `bool` | `' '.join, len, max, range, self._embedder.embed_documents, self._store.chunks, self._store.indexed_in, self._store.segments, self._store.set_indexed, self._store.set_segment_vectors, self._vectors.upsert` | `api.VideoFAQ._save, api.VideoFAQ.ingest_media, api.VideoFAQ.sync` | — | `self._embedder.embed_documents` | —
`VideoFAQ._unindex L266–276` | `self, video_id: str` | `None` | `ValueError, self._store.chunks, self._store.indexed_in, self._store.set_indexed, self._vectors.delete` | `api.VideoFAQ._save, api.VideoFAQ.delete_video` | — | — | `ValueError`
`VideoFAQ.close L278–279` | `self` | `None` | `self._store.close` | `api.VideoFAQ.__exit__, api.VideoFAQ.close, storage.TranscriptStore.__init__, storage.TranscriptStore.close, test_media.test_legacy_database_and_duplicate, test_search.test_newer_database_is_refused, test_stores.database, test_stores.vectors` | — | — | —
`VideoFAQ.__enter__ L281–282` | `self` | `Self` | — | — | — | — | —
`VideoFAQ.__exit__ L284–290` | `self, exc_type: type[BaseException] \| None, exc: BaseException \| None, tb: TracebackType \| None` | `None` | `self.close` | — | — | — | —
`_file_hash L293–295` | `path: Path` | `str` | `hashlib.file_digest, hashlib.file_digest(file, 'sha256').hexdigest, path.open` | `api.VideoFAQ.ingest_media, api.VideoFAQ.ingest_transcript` | — | — | —

## src/videofaq/chunking.py · 9032b2a4fe28

Classes ChunkSettings. Internal imports .models, .text. Standard and external imports hashlib, math, re, collections, collections.abc, pydantic.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`ChunkSettings.check_limits L28–33` | `self` | — | `ValueError, max, model_validator` | — | — | — | `ValueError`
`build_chunks L36–59` | `document: VideoDocument, segments: Sequence[TranscriptSegment], settings: ChunkSettings \| None=None` | `list[Chunk]` | `' '.join, Chunk, ChunkSettings, _chunk_id, _group, _keywords, dict.fromkeys, document.model_dump, enumerate, max, sorted, tuple, zip` | `api.VideoFAQ.__init__, api.VideoFAQ._save, test_search.ids, test_search.test_metadata, test_search.test_passages_overlap_and_respect_the_limit, test_stores.chunks, test_stores.test_many_passages` | — | — | —
`_chunk_id L62–64` | `video_id: str, position: int` | `str` | `f'{video_id}\x00{position}'.encode, hashlib.sha256, hashlib.sha256(f'{video_id}\x00{position}'.encode()).hexdigest` | `chunking.build_chunks` | — | — | —
`_group L67–91` | `segments: Sequence[TranscriptSegment], limits: ChunkSettings` | `list[list[TranscriptSegment]]` | `_tail, current.append, groups.append, len, s.text.split, sum` | `chunking.build_chunks` | — | — | —
`_tail L94–108` | `group: list[TranscriptSegment], following: TranscriptSegment, limits: ChunkSettings` | `list[TranscriptSegment]` | `following.text.split, len, reversed, segment.text.split, tail.insert` | `chunking._group` | — | — | —
`_keywords L111–133` | `passages: list[list[str]]` | `list[tuple[str, ...]]` | `Counter, _candidates, any, chosen.append, len, math.log, set, sorted, t.split, term.split, terms.append, tuple` | `chunking.build_chunks` | — | — | —
`_candidates L136–146` | `texts: list[str]` | — | `len, re.split, w.isdigit, words, zip` | `chunking._keywords` | — | — | —

## src/videofaq/cli.py · d20cbc8d8f15

Classes —. Internal imports .api, .embeddings, .media. Standard and external imports argparse, sqlite3, sys.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`_parser L10–51` | — | `argparse.ArgumentParser` | `argparse.ArgumentParser, command.add_argument, commands.add_parser, delete.add_argument, ingest.add_argument, media.add_argument, parser.add_argument, parser.add_subparsers, search.add_argument` | `cli.main` | — | — | —
`_run L54–104` | `rag: VideoFAQ, args: argparse.Namespace` | `int` | `ValueError, print, provider, rag.delete_video, rag.ingest_media, rag.ingest_transcript, rag.search, rag.sync, rag.videos, report.failed.items` | `cli.main, pgvector.PgVectorStore._exists, pgvector.PgVectorStore.delete, pgvector.PgVectorStore.search, pgvector.PgVectorStore.upsert` | — | — | `ValueError`
`main L107–115` | — | `int` | `FastEmbedder, VideoFAQ, _parser, _parser().parse_args, _run, print` | `test_cli.test_cli, test_media.test_cli_missing_provider, test_media.test_faster_whisper_cli` | `_run` | `FastEmbedder` | `(OSError, ValueError, RuntimeError, sqlite3.Error)`

## src/videofaq/embeddings.py · bfaa01e1b793

Classes Embedder, FastEmbedder. Internal imports —. Standard and external imports collections.abc, functools, typing, fastembed.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`Embedder.embed_documents L12–12` | `self, texts: Sequence[str]` | `list[list[float]]` | — | `api.VideoFAQ._index` | — | — | —
`Embedder.embed_query L14–14` | `self, text: str` | `list[float]` | — | `conftest.ToyEmbedder.embed_documents, search.search` | — | — | —
`FastEmbedder.__init__ L20–22` | `self, model: str='BAAI/bge-small-en-v1.5'` | — | — | `cli.main, run.main` | — | — | —
`FastEmbedder._engine L25–30` | `self` | — | `RuntimeError, TextEmbedding` | — | — | `TextEmbedding` | `ImportError, RuntimeError`
`FastEmbedder.embed_documents L32–34` | `self, texts: Sequence[str]` | `list[list[float]]` | `list, self._engine.embed, v.tolist` | `api.VideoFAQ._index` | — | `self._engine.embed` | —
`FastEmbedder.embed_query L36–37` | `self, text: str` | `list[float]` | `iter, next, next(iter(self._engine.query_embed(text))).tolist, self._engine.query_embed` | `conftest.ToyEmbedder.embed_documents, search.search` | — | `next(iter(self._engine.query_embed(text))).tolist, self._engine.query_embed` | —

## src/videofaq/media.py · 911dc976c7eb

Classes SpeechSegment, Transcription, Transcriber, FasterWhisper, OpenAIWhisper. Internal imports .models. Standard and external imports functools, pathlib, typing, pydantic, faster_whisper, whisper.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`media_files L25–42` | `path: Path` | `list[Path]` | `FileNotFoundError, ValueError, p.as_posix, p.is_file, p.is_symlink, p.suffix.lower, path.exists, path.is_file, path.rglob, path.suffix.lower, sorted` | `api.VideoFAQ.ingest_media` | — | — | `FileNotFoundError, ValueError`
`Transcriber.transcribe L56–58` | `self, path: Path, *, language: str \| None, word_timestamps: bool` | `Transcription` | — | `api.VideoFAQ.ingest_media, media.FasterWhisper.transcribe, media.OpenAIWhisper.transcribe, test_media.test_faster_whisper_cli, test_media.test_missing_extra` | — | — | —
`_word L61–62` | `word: str, start: float, end: float` | `WordTimestamp` | `WordTimestamp` | `media.FasterWhisper.transcribe, media.OpenAIWhisper.transcribe` | — | — | —
`FasterWhisper.__init__ L66–67` | `self, model: str='base.en'` | — | — | `api.VideoFAQ.ingest_media, test_media.test_faster_whisper_cli` | — | — | —
`FasterWhisper._engine L70–77` | `self` | — | `RuntimeError, WhisperModel` | — | — | — | `ImportError, RuntimeError`
`FasterWhisper.transcribe L79–111` | `self, path: Path, *, language: str \| None=None, word_timestamps: bool=False` | `Transcription` | `SpeechSegment, Transcription, ValueError, _word, engine.transcribe, s.text.strip, str, tuple` | `api.VideoFAQ.ingest_media, media.FasterWhisper.transcribe, media.OpenAIWhisper.transcribe, test_media.test_faster_whisper_cli, test_media.test_missing_extra` | — | — | `IndexError, ValueError`
`OpenAIWhisper.__init__ L117–118` | `self, model: str='base.en'` | — | — | `test_media.test_openai_whisper` | — | — | —
`OpenAIWhisper._engine L121–126` | `self` | — | `RuntimeError, whisper.load_model` | — | — | — | `ImportError, RuntimeError`
`OpenAIWhisper.transcribe L128–156` | `self, path: Path, *, language: str \| None=None, word_timestamps: bool=False` | `Transcription` | `SpeechSegment, Transcription, _word, s.get, s['text'].strip, self._engine.transcribe, str, tuple` | `api.VideoFAQ.ingest_media, media.FasterWhisper.transcribe, media.OpenAIWhisper.transcribe, test_media.test_faster_whisper_cli, test_media.test_missing_extra` | — | — | —

## src/videofaq/models.py · 441ccdb06366

Classes _Record, VideoDocument, _Interval, WordTimestamp, VideoCitation, TranscriptSegment, Chunk, SearchResult, IngestReport. Internal imports —. Standard and external imports urllib.parse, pydantic.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`_Interval.check_interval L30–33` | `self` | — | `ValueError, model_validator` | — | — | — | `ValueError`
`Chunk.deep_link L65–66` | `self` | `str \| None` | `deep_link` | `models.Chunk.deep_link, models.SearchResult.deep_link, test_search.test_deep_links` | — | — | —
`SearchResult.citation L80–81` | `self` | `VideoCitation` | `VideoCitation.model_validate, self.model_dump` | — | — | — | —
`SearchResult.deep_link L84–85` | `self` | `str \| None` | `deep_link` | `models.Chunk.deep_link, models.SearchResult.deep_link, test_search.test_deep_links` | — | — | —
`deep_link L97–107` | `url: str \| None, seconds: float` | `str \| None` | `(parts.hostname or '').removeprefix, (parts.hostname or '').removeprefix('www.').removeprefix, int, parse_qsl, parts._replace, query.append, urlencode, urlsplit, urlunsplit` | `models.Chunk.deep_link, models.SearchResult.deep_link, test_search.test_deep_links` | — | — | —

## src/videofaq/search.py · 10959335770e

Classes —. Internal imports .embeddings, .models, .storage, .stores, .text. Standard and external imports collections, collections.abc.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`search L18–69` | `store: TranscriptStore, query: str, top_k: int, *, embedder: Embedder \| None=None, vectors: VectorStore \| None=None, video_ids: Sequence[str] \| None=None, min_similarity: float=0` | `list[SearchResult]` | `' OR '.join, ValueError, _results, _spoken, chunks.items, chunks.setdefault, content_words, coverage.get, defaultdict, dict.fromkeys, embedder.embed_query, enumerate, list, max, ranked.append, ranked.sort, similarities.get, sorted, store.closest, store.coverage, store.match, vectors.search` | `api.VideoFAQ.search, azure.AzureAISearchStore.search, cli._run, demo.main, media.main, run.evaluate, search.search, test_media.test_directory_continues_and_resumes, test_media.test_directory_search_and_reopen, test_media.test_faster_whisper_cli, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper, test_media.test_silent_recording, test_search.test_changed_model_needs_sync, test_search.test_limits_and_filter, test_search.test_other_store_is_protected, test_search.test_questions, test_search.test_result_from_a_shared_store, test_stores.test_contract, test_stores.test_many_passages, test_stores.test_video_lifecycle, test_videofaq.test_accents_and_symbols, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic, test_videofaq.test_markup_and_speakers, test_videofaq.test_retrieval` | — | `embedder.embed_query` | `ValueError`
`_results L72–102` | `store: TranscriptStore, ranked: Iterable[tuple[Chunk, int \| None, float, float \| None]], top_k: int` | `list[SearchResult]` | `SearchResult, len, results.append, seen.add, set, store.segments, store.segments(chunk.video_id, [segment_id])[0].model_dump` | `search.search` | — | — | —
`_spoken L105–121` | `store: TranscriptStore, expression: str, chunk: Chunk` | `int \| None` | `len, marked[start:position].split, store.highlight, store.segments, words` | `search.search` | — | — | —

## src/videofaq/storage.py · b6423ef5a5dc

Classes TranscriptStore. Internal imports .models. Standard and external imports json, math, sqlite3, array, collections.abc, pathlib.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`TranscriptStore.__init__ L19–26` | `self, path: str \| Path` | — | `self._prepare, self.db.close, sqlite3.connect` | `api.VideoFAQ.__init__, test_stores.database` | — | — | `BaseException`
`TranscriptStore._prepare L28–52` | `self` | `None` | `ValueError, self.db.execute, self.db.execute('PRAGMA user_version').fetchone` | `storage.TranscriptStore.__init__` | `self.db.execute, self.db.execute('PRAGMA user_version').fetchone` | — | `ValueError`
`TranscriptStore.add L54–96` | `self, document: VideoDocument, segments: Sequence[TranscriptSegment], chunks: Sequence[Chunk], words: dict[int, tuple[WordTimestamp, ...]] \| None=None, *, content_hash: str \| None=None, replace: bool=False` | `None` | `(words or {}).items, ValueError, document.model_dump, enumerate, segment.model_dump, self._add_chunks, self._delete, self.db.execute, self.db.executemany` | `api.VideoFAQ._save, search._results, test_stores.chunks, test_stores.test_many_passages` | `self.db.execute, self.db.executemany` | — | `ValueError`
`TranscriptStore.add_chunks L98–100` | `self, chunks: Sequence[Chunk]` | `None` | `self._add_chunks` | `api.VideoFAQ.__init__` | — | — | —
`TranscriptStore._add_chunks L102–123` | `self, chunks: Sequence[Chunk]` | `None` | `' . '.join, json.dumps, self.db.execute` | `storage.TranscriptStore.add, storage.TranscriptStore.add_chunks` | `self.db.execute` | — | —
`TranscriptStore.delete L125–127` | `self, video_id: str` | `None` | `self._delete` | `api.VideoFAQ._unindex, api.VideoFAQ.delete_video, chroma.ChromaStore.delete, qdrant.QdrantStore.delete, test_stores.test_contract, test_stores.test_many_passages` | — | — | —
`TranscriptStore._delete L129–138` | `self, video_id: str` | `None` | `self.db.execute` | `storage.TranscriptStore.add, storage.TranscriptStore.delete` | `self.db.execute` | — | —
`TranscriptStore.get_words L140–146` | `self, video_id: str, segment_id: int` | `list[WordTimestamp]` | `WordTimestamp, self.db.execute` | `api.VideoFAQ.get_words, media.main, test_media.test_directory_search_and_reopen, test_media.test_faster_whisper_cli, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper` | `self.db.execute` | — | —
`TranscriptStore.get_video L148–150` | `self, video_id: str` | `VideoDocument \| None` | `VideoDocument, self._video` | `api.VideoFAQ.__init__, api.VideoFAQ.delete_video, api.VideoFAQ.get_video, api.VideoFAQ.ingest_media, test_media.test_directory_search_and_reopen, test_stores.test_azure_rejection_can_be_retried, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic` | — | — | —
`TranscriptStore.videos L152–154` | `self` | `list[VideoDocument]` | `VideoDocument, self.db.execute` | `api.VideoFAQ.sync, api.VideoFAQ.videos, cli._run` | `self.db.execute` | — | —
`TranscriptStore.content_hash L156–158` | `self, video_id: str` | `str \| None` | `self._video` | `api.VideoFAQ.ingest_media` | — | — | —
`TranscriptStore.indexed_in L160–163` | `self, video_id: str` | `tuple[str \| None, str \| None]` | `self._video` | `api.VideoFAQ._index, api.VideoFAQ._unindex` | — | — | —
`TranscriptStore.set_indexed L165–170` | `self, video_id: str, store: str \| None, model: str \| None` | `None` | `self.db.execute` | `api.VideoFAQ._index, api.VideoFAQ._unindex` | `self.db.execute` | — | —
`TranscriptStore.has_other_model L172–179` | `self, store: str, model: str` | `bool` | `bool, self.db.execute, self.db.execute('SELECT EXISTS (SELECT 1 FROM videos\n                   WHERE index_store=? AND index_model<>?)', (store, model)).fetchone` | `api.VideoFAQ.search` | `self.db.execute, self.db.execute('SELECT EXISTS (SELECT 1 FROM videos\n                   WHERE index_store=? AND index_model<>?)', (store, model)).fetchone` | — | —
`TranscriptStore.unchunked L181–187` | `self` | `list[str]` | `rows.fetchall, self.db.execute` | `api.VideoFAQ.__init__` | `self.db.execute` | — | —
`TranscriptStore._video L189–192` | `self, video_id: str` | `sqlite3.Row \| None` | `self.db.execute, self.db.execute('SELECT * FROM videos WHERE video_id=?', (video_id,)).fetchone` | `storage.TranscriptStore.content_hash, storage.TranscriptStore.get_video, storage.TranscriptStore.indexed_in` | `self.db.execute, self.db.execute('SELECT * FROM videos WHERE video_id=?', (video_id,)).fetchone` | — | —
`TranscriptStore.segments L194–204` | `self, video_id: str, segment_ids: Sequence[int] \| None=None` | `list[TranscriptSegment]` | `TranscriptSegment, json.dumps, self.db.execute` | `api.VideoFAQ.__init__, api.VideoFAQ._index, search._results, search._spoken` | `self.db.execute` | — | —
`TranscriptStore.chunks L206–210` | `self, video_id: str` | `list[Chunk]` | `_chunk, self.db.execute` | `api.VideoFAQ._index, api.VideoFAQ._unindex, api.VideoFAQ.get_chunks` | `self.db.execute` | — | —
`TranscriptStore.match L212–228` | `self, expression: str, limit: int, video_ids: Sequence[str] \| None` | `Iterator[Chunk]` | `_chunk, json.dumps, list, self.db.execute` | `fake_azure.FakeAzure._answer, search.search, subtitles.parse_transcript` | `self.db.execute` | — | —
`TranscriptStore.coverage L230–246` | `self, terms: Sequence[str], chunk_ids: Sequence[str]` | `dict[str, float]` | `found.get, json.dumps, len, list, self.db.execute` | `search.search` | `self.db.execute` | — | —
`TranscriptStore.set_segment_vectors L248–262` | `self, video_id: str, segment_ids: Sequence[int], vectors: Sequence[Sequence[float]]` | `None` | `_unit, _unit(vector).tobytes, self.db.execute, self.db.executemany, zip` | `api.VideoFAQ._index` | `self.db.execute, self.db.executemany` | — | —
`TranscriptStore.closest L264–280` | `self, chunk: Chunk, target: Sequence[float]` | `tuple[int \| None, float]` | `_unit, array, json.dumps, self.db.execute, sum, zip` | `search.search` | `self.db.execute` | — | —
`TranscriptStore.highlight L282–290` | `self, expression: str, chunk_id: str, mark: str` | `str \| None` | `self.db.execute, self.db.execute("SELECT highlight(chunk_index, 0, ?, '') FROM chunk_index\n               WHERE chunk_index MATCH ? AND\n                     rowid = (SELECT id FROM chunks WHERE chunk_id=?)", (mark, '{text} : (' + expression + ')', chunk_id)).fetchone` | `search._spoken` | `self.db.execute, self.db.execute("SELECT highlight(chunk_index, 0, ?, '') FROM chunk_index\n               WHERE chunk_index MATCH ? AND\n                     rowid = (SELECT id FROM chunks WHERE chunk_id=?)", (mark, '{text} : (' + expression + ')', chunk_id)).fetchone` | — | —
`TranscriptStore.close L292–293` | `self` | `None` | `self.db.close` | `api.VideoFAQ.__exit__, api.VideoFAQ.close, storage.TranscriptStore.__init__, storage.TranscriptStore.close, test_media.test_legacy_database_and_duplicate, test_search.test_newer_database_is_refused, test_stores.database, test_stores.vectors` | — | — | —
`_unit L296–301` | `vector: Sequence[float]` | `array` | `ValueError, array, math.hypot` | `local.LocalStore.search, local.LocalStore.upsert, storage.TranscriptStore.closest, storage.TranscriptStore.set_segment_vectors` | — | — | `ValueError`
`_chunk L304–308` | `row: sqlite3.Row` | `Chunk` | `Chunk, json.loads, row.keys` | `azure.AzureAISearchStore.search, local.LocalStore.search, storage.TranscriptStore.chunks, storage.TranscriptStore.match` | — | — | —

## src/videofaq/stores/__init__.py · 52013aba1072

Classes —. Internal imports .azure, .base, .chroma, .local, .pgvector, .qdrant. Standard and external imports —.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---

## src/videofaq/stores/azure.py · ef2bc50135aa

Classes AzureAISearchStore. Internal imports ..models, .base. Standard and external imports collections.abc, datetime, azure.search.documents.indexes.models, azure.search.documents.models, azure.search.documents, azure.search.documents.indexes.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`AzureAISearchStore.__init__ L17–27` | `self, endpoint: str, credential, index: str='videofaq', **options` | — | `RuntimeError, SearchClient, SearchIndexClient, endpoint.rstrip` | `test_stores.azure_store` | — | — | `ImportError, RuntimeError`
`AzureAISearchStore.upsert L29–43` | `self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]` | `None` | `_check, _document, _schema, batches, len, list, map, self._documents.upload_documents, self._exists, self._indexes.create_index, zip` | `api.VideoFAQ._index, chroma.ChromaStore.upsert, qdrant.QdrantStore.upsert, test_stores.test_contract, test_stores.test_many_passages` | — | — | —
`AzureAISearchStore.search L45–65` | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | `' or '.join, VectorizedQuery, _chunk, list, map, self._documents.search, self._exists, video_id.replace` | `api.VideoFAQ.search, azure.AzureAISearchStore.search, cli._run, demo.main, media.main, run.evaluate, search.search, test_media.test_directory_continues_and_resumes, test_media.test_directory_search_and_reopen, test_media.test_faster_whisper_cli, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper, test_media.test_silent_recording, test_search.test_changed_model_needs_sync, test_search.test_limits_and_filter, test_search.test_other_store_is_protected, test_search.test_questions, test_search.test_result_from_a_shared_store, test_stores.test_contract, test_stores.test_many_passages, test_stores.test_video_lifecycle, test_videofaq.test_accents_and_symbols, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic, test_videofaq.test_markup_and_speakers, test_videofaq.test_retrieval` | — | — | —
`AzureAISearchStore.delete L67–72` | `self, chunk_ids: Sequence[str]` | `None` | `_check, batches, self._documents.delete_documents, self._exists` | `api.VideoFAQ._unindex, api.VideoFAQ.delete_video, chroma.ChromaStore.delete, qdrant.QdrantStore.delete, test_stores.test_contract, test_stores.test_many_passages` | — | — | —
`AzureAISearchStore._exists L74–77` | `self` | `bool` | `self._indexes.list_index_names` | `azure.AzureAISearchStore.delete, azure.AzureAISearchStore.search, azure.AzureAISearchStore.upsert, pgvector.PgVectorStore.delete, pgvector.PgVectorStore.search, pgvector.PgVectorStore.upsert` | — | — | —
`_check L80–85` | `results` | `None` | `RuntimeError, len` | `azure.AzureAISearchStore.delete, azure.AzureAISearchStore.upsert` | — | — | `RuntimeError`
`_document L88–92` | `chunk: Chunk` | `dict` | `chunk.model_dump, datetime.now, datetime.now(UTC).isoformat` | `azure.AzureAISearchStore.upsert` | — | — | —
`_chunk L95–96` | `document: dict` | `Chunk` | `Chunk, document.items` | `azure.AzureAISearchStore.search, local.LocalStore.search, storage.TranscriptStore.chunks, storage.TranscriptStore.match` | — | — | —
`_schema L99–174` | `name: str, dimensions: int` | — | `HnswAlgorithmConfiguration, SearchField, SearchIndex, SearchableField, SemanticConfiguration, SemanticField, SemanticPrioritizedFields, SemanticSearch, SimpleField, VectorSearch, VectorSearchProfile, kind.Collection` | `azure.AzureAISearchStore.upsert` | — | — | —

## src/videofaq/stores/base.py · 1af5c6b843f4

Classes VectorStore. Internal imports ..models. Standard and external imports collections.abc, typing.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`VectorStore.upsert L11–14` | `self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]` | `None` | — | `api.VideoFAQ._index, chroma.ChromaStore.upsert, qdrant.QdrantStore.upsert, test_stores.test_contract, test_stores.test_many_passages` | — | — | —
`VectorStore.search L16–19` | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | — | `api.VideoFAQ.search, azure.AzureAISearchStore.search, cli._run, demo.main, media.main, run.evaluate, search.search, test_media.test_directory_continues_and_resumes, test_media.test_directory_search_and_reopen, test_media.test_faster_whisper_cli, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper, test_media.test_silent_recording, test_search.test_changed_model_needs_sync, test_search.test_limits_and_filter, test_search.test_other_store_is_protected, test_search.test_questions, test_search.test_result_from_a_shared_store, test_stores.test_contract, test_stores.test_many_passages, test_stores.test_video_lifecycle, test_videofaq.test_accents_and_symbols, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic, test_videofaq.test_markup_and_speakers, test_videofaq.test_retrieval` | — | — | —
`VectorStore.delete L21–22` | `self, chunk_ids: Sequence[str]` | `None` | — | `api.VideoFAQ._unindex, api.VideoFAQ.delete_video, chroma.ChromaStore.delete, qdrant.QdrantStore.delete, test_stores.test_contract, test_stores.test_many_passages` | — | — | —
`batches L25–27` | `items: Sequence, size: int` | `Iterator[Sequence]` | `len, range` | `azure.AzureAISearchStore.delete, azure.AzureAISearchStore.upsert, chroma.ChromaStore.upsert, qdrant.QdrantStore.upsert` | — | — | —

## src/videofaq/stores/chroma.py · f96befaf17f6

Classes ChromaStore. Internal imports ..models, .base. Standard and external imports json, collections.abc.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`ChromaStore.__init__ L11–15` | `self, client, collection: str='videofaq'` | — | `client.get_or_create_collection` | `test_stores.vectors` | — | — | —
`ChromaStore.upsert L17–26` | `self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]` | `None` | `_metadata, batches, list, self.collection.upsert, zip` | `api.VideoFAQ._index, chroma.ChromaStore.upsert, qdrant.QdrantStore.upsert, test_stores.test_contract, test_stores.test_many_passages` | — | — | —
`ChromaStore.search L28–44` | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | `Chunk.model_validate_json, list, self.collection.query, zip` | `api.VideoFAQ.search, azure.AzureAISearchStore.search, cli._run, demo.main, media.main, run.evaluate, search.search, test_media.test_directory_continues_and_resumes, test_media.test_directory_search_and_reopen, test_media.test_faster_whisper_cli, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper, test_media.test_silent_recording, test_search.test_changed_model_needs_sync, test_search.test_limits_and_filter, test_search.test_other_store_is_protected, test_search.test_questions, test_search.test_result_from_a_shared_store, test_stores.test_contract, test_stores.test_many_passages, test_stores.test_video_lifecycle, test_videofaq.test_accents_and_symbols, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic, test_videofaq.test_markup_and_speakers, test_videofaq.test_retrieval` | — | — | —
`ChromaStore.delete L46–48` | `self, chunk_ids: Sequence[str]` | `None` | `list, self.collection.delete` | `api.VideoFAQ._unindex, api.VideoFAQ.delete_video, chroma.ChromaStore.delete, qdrant.QdrantStore.delete, test_stores.test_contract, test_stores.test_many_passages` | — | — | —
`_metadata L51–65` | `chunk: Chunk` | `dict` | `', '.join, chunk.model_dump, flat.items, json.dumps` | `chroma.ChromaStore.upsert` | — | — | —

## src/videofaq/stores/local.py · 71a1bbb5a13b

Classes LocalStore. Internal imports ..models, ..storage. Standard and external imports collections.abc, numpy.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`LocalStore.__init__ L12–13` | `self, store: TranscriptStore` | — | — | `api.VideoFAQ.__init__, test_stores.vectors` | — | — | —
`LocalStore.upsert L15–26` | `self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]` | `None` | `_unit, _unit(vector).tobytes, self._db.executemany, zip` | `api.VideoFAQ._index, chroma.ChromaStore.upsert, qdrant.QdrantStore.upsert, test_stores.test_contract, test_stores.test_many_passages` | `self._db.executemany` | — | —
`LocalStore.search L28–50` | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | `','.join, ValueError, _chunk, _numpy, _unit, _unit(vector).tobytes, any, b''.join, float, found.append, len, matrix.reshape, np.argsort, np.frombuffer, self._db.execute, self._db.execute(f'{_CHUNKS} WHERE chunks.id=?', (rows[i]['chunk'],)).fetchone, self._db.execute(sql, tuple(video_ids or ())).fetchall, tuple` | `api.VideoFAQ.search, azure.AzureAISearchStore.search, cli._run, demo.main, media.main, run.evaluate, search.search, test_media.test_directory_continues_and_resumes, test_media.test_directory_search_and_reopen, test_media.test_faster_whisper_cli, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper, test_media.test_silent_recording, test_search.test_changed_model_needs_sync, test_search.test_limits_and_filter, test_search.test_other_store_is_protected, test_search.test_questions, test_search.test_result_from_a_shared_store, test_stores.test_contract, test_stores.test_many_passages, test_stores.test_video_lifecycle, test_videofaq.test_accents_and_symbols, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic, test_videofaq.test_markup_and_speakers, test_videofaq.test_retrieval` | `self._db.execute, self._db.execute(f'{_CHUNKS} WHERE chunks.id=?', (rows[i]['chunk'],)).fetchone, self._db.execute(sql, tuple(video_ids or ())).fetchall` | — | `ValueError`
`LocalStore.delete L52–57` | `self, chunk_ids: Sequence[str]` | `None` | `self._db.executemany` | `api.VideoFAQ._unindex, api.VideoFAQ.delete_video, chroma.ChromaStore.delete, qdrant.QdrantStore.delete, test_stores.test_contract, test_stores.test_many_passages` | `self._db.executemany` | — | —
`_numpy L60–65` | — | — | `RuntimeError` | `local.LocalStore.search` | — | — | `ImportError, RuntimeError`

## src/videofaq/stores/pgvector.py · 09e30fab2dc3

Classes PgVectorStore. Internal imports ..models. Standard and external imports json, collections.abc, psycopg, psycopg, psycopg.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`PgVectorStore.__init__ L16–21` | `self, connection, table: str='videofaq_chunks'` | — | `sql.Identifier` | `test_stores.vectors` | — | — | —
`PgVectorStore._run L23–32` | `self, statement: str, values=None, *, many: bool=False, **parts` | — | `cursor.execute, cursor.executemany, self.connection.cursor, sql.SQL, sql.SQL(statement).format` | `cli.main, pgvector.PgVectorStore._exists, pgvector.PgVectorStore.delete, pgvector.PgVectorStore.search, pgvector.PgVectorStore.upsert` | `cursor.execute, cursor.executemany` | — | —
`PgVectorStore._exists L34–36` | `self` | `bool` | `self._run, self._run('SELECT to_regclass(%s)', (name,)).fetchone, self.table.as_string` | `azure.AzureAISearchStore.delete, azure.AzureAISearchStore.search, azure.AzureAISearchStore.upsert, pgvector.PgVectorStore.delete, pgvector.PgVectorStore.search, pgvector.PgVectorStore.upsert` | `self._run, self._run('SELECT to_regclass(%s)', (name,)).fetchone` | — | —
`PgVectorStore.upsert L38–83` | `self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]` | `None` | `_literal, chunk.model_dump, json.dumps, len, list, self._exists, self._run, self.connection.transaction, sql.Literal, zip` | `api.VideoFAQ._index, chroma.ChromaStore.upsert, qdrant.QdrantStore.upsert, test_stores.test_contract, test_stores.test_many_passages` | `self._run` | — | —
`PgVectorStore.search L85–109` | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | `Chunk.model_validate, _literal, float, list, self._exists, self._run, self._run('SELECT metadata, 1 - (embedding <=> %(vector)s::vector) FROM {table}\n                   ' + ('ORDER BY embedding <=> %(vector)s::vector' if video_ids is None else 'WHERE video_id = ANY(%(ids)s::text[]) ORDER BY (embedding <=> %(vector)s::vector) + 0') + ' LIMIT %(limit)s', {'vector': _literal(vector), 'ids': None if video_ids is None else list(video_ids), 'limit': limit}).fetchall, self.connection.transaction` | `api.VideoFAQ.search, azure.AzureAISearchStore.search, cli._run, demo.main, media.main, run.evaluate, search.search, test_media.test_directory_continues_and_resumes, test_media.test_directory_search_and_reopen, test_media.test_faster_whisper_cli, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper, test_media.test_silent_recording, test_search.test_changed_model_needs_sync, test_search.test_limits_and_filter, test_search.test_other_store_is_protected, test_search.test_questions, test_search.test_result_from_a_shared_store, test_stores.test_contract, test_stores.test_many_passages, test_stores.test_video_lifecycle, test_videofaq.test_accents_and_symbols, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic, test_videofaq.test_markup_and_speakers, test_videofaq.test_retrieval` | `self._run, self._run('SELECT metadata, 1 - (embedding <=> %(vector)s::vector) FROM {table}\n                   ' + ('ORDER BY embedding <=> %(vector)s::vector' if video_ids is None else 'WHERE video_id = ANY(%(ids)s::text[]) ORDER BY (embedding <=> %(vector)s::vector) + 0') + ' LIMIT %(limit)s', {'vector': _literal(vector), 'ids': None if video_ids is None else list(video_ids), 'limit': limit}).fetchall` | `self._run('SELECT metadata, 1 - (embedding <=> %(vector)s::vector) FROM {table}\n                   ' + ('ORDER BY embedding <=> %(vector)s::vector' if video_ids is None else 'WHERE video_id = ANY(%(ids)s::text[]) ORDER BY (embedding <=> %(vector)s::vector) + 0') + ' LIMIT %(limit)s', {'vector': _literal(vector), 'ids': None if video_ids is None else list(video_ids), 'limit': limit}).fetchall` | —
`PgVectorStore.delete L111–116` | `self, chunk_ids: Sequence[str]` | `None` | `list, self._exists, self._run, self.connection.transaction` | `api.VideoFAQ._unindex, api.VideoFAQ.delete_video, chroma.ChromaStore.delete, qdrant.QdrantStore.delete, test_stores.test_contract, test_stores.test_many_passages` | `self._run` | — | —
`_literal L119–120` | `vector: Sequence[float]` | `str` | `','.join, map` | `pgvector.PgVectorStore.search, pgvector.PgVectorStore.upsert` | — | — | —

## src/videofaq/stores/qdrant.py · 044add7b7916

Classes QdrantStore. Internal imports ..models, .base. Standard and external imports collections.abc, uuid, qdrant_client, qdrant_client.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`QdrantStore.__init__ L11–14` | `self, client, collection: str='videofaq'` | — | — | `test_stores.vectors` | — | — | —
`QdrantStore.upsert L16–42` | `self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]` | `None` | `UUID, batches, chunk.model_dump, len, list, models.PointStruct, models.VectorParams, self.client.collection_exists, self.client.create_collection, self.client.create_payload_index, self.client.upsert, str, zip` | `api.VideoFAQ._index, chroma.ChromaStore.upsert, qdrant.QdrantStore.upsert, test_stores.test_contract, test_stores.test_many_passages` | — | — | —
`QdrantStore.search L44–64` | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | `Chunk.model_validate, list, models.FieldCondition, models.Filter, models.MatchAny, self.client.collection_exists, self.client.query_points` | `api.VideoFAQ.search, azure.AzureAISearchStore.search, cli._run, demo.main, media.main, run.evaluate, search.search, test_media.test_directory_continues_and_resumes, test_media.test_directory_search_and_reopen, test_media.test_faster_whisper_cli, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper, test_media.test_silent_recording, test_search.test_changed_model_needs_sync, test_search.test_limits_and_filter, test_search.test_other_store_is_protected, test_search.test_questions, test_search.test_result_from_a_shared_store, test_stores.test_contract, test_stores.test_many_passages, test_stores.test_video_lifecycle, test_videofaq.test_accents_and_symbols, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic, test_videofaq.test_markup_and_speakers, test_videofaq.test_retrieval` | — | — | —
`QdrantStore.delete L66–70` | `self, chunk_ids: Sequence[str]` | `None` | `UUID, self.client.collection_exists, self.client.delete, str` | `api.VideoFAQ._unindex, api.VideoFAQ.delete_video, chroma.ChromaStore.delete, qdrant.QdrantStore.delete, test_stores.test_contract, test_stores.test_many_passages` | — | — | —

## src/videofaq/subtitles.py · 84ddba76c929

Classes —. Internal imports .models. Standard and external imports html, re, pathlib.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`_seconds L10–20` | `value: str, vtt: bool` | `float` | `ValueError, map, match.groups, re.fullmatch` | `subtitles.parse_transcript` | — | — | `ValueError`
`_clean L23–29` | `text: str` | `tuple[str, str \| None]` | `' '.join, html.unescape, html.unescape(text).split, len, re.findall, re.sub, s.strip, speakers.pop` | `subtitles.parse_transcript` | — | — | —
`parse_transcript L32–77` | `path: str \| Path, video_id: str, language: str \| None=None` | `list[TranscriptSegment]` | `' '.join, Path, TranscriptSegment, ValueError, _clean, _seconds, any, block.split, blocks.pop, len, lines.pop, lines[0].split, lines[0].strip, lines[0].strip().isdecimal, path.read_text, path.read_text(encoding='utf-8-sig').strip, path.suffix.lower, re.match, re.split, segments.append` | `api.VideoFAQ.ingest_transcript, test_videofaq.test_bom_and_hours, test_videofaq.test_invalid, test_videofaq.test_markup_and_speakers, test_videofaq.test_srt, test_videofaq.test_vtt` | — | — | `ValueError`

## src/videofaq/text.py · 654ebae8b661

Classes —. Internal imports —. Standard and external imports re.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`words L21–22` | `text: str` | `list[str]` | `re.findall, text.casefold` | `chunking._candidates, search._spoken, text.content_words` | — | — | —
`content_words L25–28` | `text: str` | `list[str]` | `words` | `conftest.ToyEmbedder.embed_query, search.search` | — | — | —

## tests/conftest.py · a0044311b713

Classes ToyEmbedder. Internal imports —. Standard and external imports math, pytest, videofaq.text.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`ToyEmbedder.__init__ L20–21` | `self` | — | — | `conftest.embedder` | — | — | —
`ToyEmbedder.embed_documents L23–25` | `self, texts` | — | `len, self.embed_query` | `api.VideoFAQ._index` | — | `self.embed_query` | —
`ToyEmbedder.embed_query L27–30` | `self, text` | — | `content_words, float, math.hypot, sum` | `conftest.ToyEmbedder.embed_documents, search.search` | — | — | —
`embedder L34–35` | — | — | `ToyEmbedder` | — | — | `ToyEmbedder` | —

## tests/fake_azure.py · 6ba8f8f3cd26

Classes FakeAzure. Internal imports —. Standard and external imports io, json, math, re, urllib.parse, requests, urllib3.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`FakeAzure.__init__ L14–18` | `self` | — | `super, super().__init__` | `test_stores.azure_store` | — | — | —
`FakeAzure.close L20–21` | `self` | — | — | `api.VideoFAQ.__exit__, api.VideoFAQ.close, storage.TranscriptStore.__init__, storage.TranscriptStore.close, test_media.test_legacy_database_and_duplicate, test_search.test_newer_database_is_refused, test_stores.database, test_stores.vectors` | — | — | —
`FakeAzure.send L23–34` | `self, request, **_` | — | `io.BytesIO, json.dumps, json.dumps(reply).encode, json.loads, requests.Response, self._answer, unquote, unquote(urlsplit(request.url).path).rstrip, urllib3.HTTPResponse, urlsplit` | — | — | — | —
`FakeAzure._answer L36–48` | `self, method, path, body` | — | `bool, f.get, path.endswith, re.match, self._search, self._write, sum` | `fake_azure.FakeAzure.send` | — | — | —
`FakeAzure._write L50–72` | `self, name, document` | — | `document.items, document.pop, isinstance, len, re.fullmatch, schema[field]['type'].startswith, set, stored.pop` | `fake_azure.FakeAzure._answer` | — | — | —
`FakeAzure._search L74–92` | `self, name, body` | — | `body.get, document.items, found.append, found.sort, i.replace, list, math.hypot, min, re.findall, self.documents[name].values, sum, zip` | `fake_azure.FakeAzure._answer` | — | — | —

## tests/test_cli.py · 6566b610b35a

Classes —. Internal imports —. Standard and external imports sys, videofaq.cli.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`test_cli L6–20` | `tmp_path, monkeypatch, capsys` | — | `capsys.readouterr, main, monkeypatch.setattr, run, str` | — | — | — | —

## tests/test_media.py · 5841fd47bc0a

Classes —. Internal imports —. Standard and external imports runpy, sqlite3, sys, types, unittest.mock, pytest, pydantic, videofaq, videofaq.cli.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`test_media_example L21–29` | `tmp_path, monkeypatch, provider, capsys` | — | `capsys.readouterr, monkeypatch.setattr, path.touch, runpy.run_path, str` | — | — | — | —
`test_cli_missing_provider L32–50` | `monkeypatch, tmp_path, capsys` | — | `capsys.readouterr, main, monkeypatch.setattr, monkeypatch.setitem, path.touch, str` | — | — | — | —
`provider L54–73` | — | — | `Mock, SpeechSegment, Transcription, WordTimestamp` | `cli._run` | — | — | —
`test_directory_search_and_reopen L76–99` | `tmp_path, provider` | — | `(tmp_path / 'team').mkdir, (tmp_path / name).touch, VideoFAQ, len, list, rag.get_video, rag.get_words, rag.ingest_media, rag.search` | — | — | — | —
`test_legacy_database_and_duplicate L102–120` | `tmp_path, provider` | — | `VideoFAQ, conn.close, conn.executescript, path.touch, provider.transcribe.assert_not_called, pytest.raises, rag.get_words, rag.ingest_media, rag.search, sqlite3.connect` | — | `conn.executescript` | — | —
`test_directory_continues_and_resumes L123–144` | `tmp_path, provider` | — | `(tmp_path / 'a.mp4').write_text, (tmp_path / name).write_text, OSError, VideoFAQ, pytest.raises, rag.ingest_media, rag.search` | — | — | — | —
`test_silent_recording L147–152` | `tmp_path` | — | `(tmp_path / 'silent.mp4').touch, Mock, Transcription, VideoFAQ, rag.get_chunks, rag.ingest_media, rag.search` | — | — | — | —
`test_bad_inputs L155–167` | `tmp_path` | — | `(tmp_path / 'test.mp4').touch, VideoFAQ, path.touch, pytest.raises, rag.ingest_media` | — | — | — | —
`test_validation L170–174` | — | — | `SpeechSegment, WordTimestamp, pytest.raises` | — | — | — | —
`test_missing_extra L181–184` | `monkeypatch, module, backend, tmp_path` | — | `backend, backend().transcribe, monkeypatch.setitem, pytest.mark.parametrize, pytest.raises` | — | — | — | —
`test_faster_whisper_cli L187–226` | `monkeypatch, tmp_path` | — | `(tmp_path / name).touch, FasterWhisper, FasterWhisper().transcribe, Mock, SimpleNamespace, VideoFAQ, engine.transcribe.assert_called_with, iter, len, main, module.WhisperModel.assert_called_once_with, monkeypatch.setattr, monkeypatch.setitem, pytest.raises, rag.get_words, rag.search, str` | — | — | — | —
`test_openai_whisper L229–253` | `monkeypatch, tmp_path` | — | `Mock, OpenAIWhisper, VideoFAQ, engine.transcribe.assert_called_once_with, module.load_model.assert_called_once_with, monkeypatch.setitem, path.touch, rag.get_words, rag.ingest_media, rag.search, str` | — | — | — | —

## tests/test_search.py · 77ebd1030d1a

Classes Shelf. Internal imports —. Standard and external imports sqlite3, pathlib, pytest, videofaq, videofaq.chunking, videofaq.models.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`cues L14–20` | `*rows` | — | `TranscriptSegment, enumerate` | `test_search.test_metadata, test_search.test_passage_boundaries, test_search.test_passages_overlap_and_respect_the_limit` | — | — | —
`srt L23–32` | `path, *texts, step=4` | — | `'\n\n'.join, enumerate, path.write_text` | `test_search.test_questions` | — | — | —
`ids L35–37` | `segments, **settings` | — | `ChunkSettings, build_chunks` | `test_search.test_passage_boundaries` | — | — | —
`test_passages_overlap_and_respect_the_limit L40–48` | — | — | `all, build_chunks, cues, len, range, set, tuple` | — | — | — | —
`test_passage_boundaries L51–62` | — | — | `ChunkSettings, cues, ids, pytest.raises, range` | — | — | — | —
`test_metadata L65–73` | — | — | `build_chunks, cues, document.model_copy, set` | — | — | — | —
`test_deep_links L76–80` | — | — | `deep_link` | — | — | — | —
`test_questions L83–103` | `tmp_path` | — | `VideoFAQ, faq.ingest_transcript, faq.search, srt` | — | — | — | —
`test_limits_and_filter L106–113` | — | — | `VideoFAQ, faq.ingest_transcript, faq.search, len` | — | — | — | —
`test_changed_model_needs_sync L116–131` | `embedder, tmp_path` | — | `VideoFAQ, faq.ingest_transcript, faq.search, faq.sync, pytest.importorskip, pytest.raises` | — | — | — | —
`Shelf.__init__ L137–138` | `self, name='shelf'` | — | — | `test_search.test_other_store_is_protected, test_search.test_partial_upload_is_cleaned_up, test_search.test_result_from_a_shared_store` | — | — | —
`Shelf.upsert L140–143` | `self, chunks, vectors` | — | `OSError` | `api.VideoFAQ._index, chroma.ChromaStore.upsert, qdrant.QdrantStore.upsert, test_stores.test_contract, test_stores.test_many_passages` | — | — | `OSError`
`Shelf.search L145–146` | `self, vector, limit, video_ids` | — | `self.items.values` | `api.VideoFAQ.search, azure.AzureAISearchStore.search, cli._run, demo.main, media.main, run.evaluate, search.search, test_media.test_directory_continues_and_resumes, test_media.test_directory_search_and_reopen, test_media.test_faster_whisper_cli, test_media.test_legacy_database_and_duplicate, test_media.test_openai_whisper, test_media.test_silent_recording, test_search.test_changed_model_needs_sync, test_search.test_limits_and_filter, test_search.test_other_store_is_protected, test_search.test_questions, test_search.test_result_from_a_shared_store, test_stores.test_contract, test_stores.test_many_passages, test_stores.test_video_lifecycle, test_videofaq.test_accents_and_symbols, test_videofaq.test_duplicate_and_persistence, test_videofaq.test_invalid_tail_is_atomic, test_videofaq.test_markup_and_speakers, test_videofaq.test_retrieval` | — | — | —
`Shelf.delete L148–150` | `self, chunk_ids` | — | `self.items.pop` | `api.VideoFAQ._unindex, api.VideoFAQ.delete_video, chroma.ChromaStore.delete, qdrant.QdrantStore.delete, test_stores.test_contract, test_stores.test_many_passages` | — | — | —
`test_partial_upload_is_cleaned_up L153–160` | `embedder` | — | `Shelf, VideoFAQ, faq.delete_video, faq.ingest_transcript, pytest.raises` | — | — | — | —
`test_other_store_is_protected L163–174` | `embedder, tmp_path` | — | `Shelf, VideoFAQ, faq.delete_video, faq.ingest_transcript, faq.search, pytest.raises` | — | — | — | —
`test_result_from_a_shared_store L177–183` | `embedder` | — | `Shelf, VideoFAQ, reader.search, writer.ingest_transcript` | — | — | — | —
`test_newer_database_is_refused L186–193` | `tmp_path` | — | `VideoFAQ, connection.close, connection.execute, db.unlink, pytest.raises, sqlite3.connect` | — | `connection.execute` | — | —

## tests/test_stores.py · 173b55740503

Classes —. Internal imports —. Standard and external imports os, uuid, pathlib, pytest, videofaq, videofaq.chunking, videofaq.models, videofaq.storage, videofaq.stores, requests, azure.core.credentials, azure.core.pipeline.transport, fake_azure.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`vectors L34–55` | `request, database` | — | `ChromaStore, LocalStore, PgVectorStore, QdrantStore, azure_store, client.close, client.delete_collection, connection.execute, os.environ.get, psycopg.connect, pytest.fixture, pytest.importorskip, pytest.importorskip('chromadb').EphemeralClient, pytest.importorskip('qdrant_client').QdrantClient, pytest.skip, uuid.uuid4` | — | `connection.execute` | — | —
`azure_store L58–73` | — | — | `AzureAISearchStore, AzureKeyCredential, FakeAzure, RequestsTransport, pytest.importorskip, requests.Session, session.mount` | `test_stores.test_azure_rejection_can_be_retried, test_stores.vectors` | — | — | —
`database L77–80` | — | — | `TranscriptStore, store.close` | — | — | — | —
`chunks L84–106` | `database` | — | `TranscriptSegment, VideoDocument, build_chunks, database.add` | `api.VideoFAQ._index, api.VideoFAQ._unindex, api.VideoFAQ.get_chunks` | — | — | —
`test_contract L109–133` | `vectors, chunks` | — | `len, pytest.approx, vectors.delete, vectors.search, vectors.upsert` | — | — | — | —
`test_many_passages L136–150` | `vectors, database` | — | `TranscriptSegment, VideoDocument, build_chunks, database.add, len, range, vectors.delete, vectors.search, vectors.upsert` | — | — | — | —
`test_video_lifecycle L153–171` | `vectors, embedder, tmp_path` | — | `VideoFAQ, faq.delete_video, faq.ingest_transcript, faq.search, faq.sync, isinstance` | — | — | — | —
`test_azure_rejection_can_be_retried L174–183` | `embedder` | — | `VideoFAQ, azure_store, faq.get_video, faq.ingest_transcript, faq.sync, len, pytest.raises` | — | — | — | —

## tests/test_videofaq.py · 162e48fcaeb2

Classes —. Internal imports —. Standard and external imports pathlib, pytest, pydantic, videofaq, videofaq.subtitles.

Function and lines | Parameters | Returns | Calls | Possible callers | SQL | Embeddings | Raises or catches
---|---|---|---|---|---|---|---
`test_srt L14–24` | — | — | `TranscriptSegment, len, parse_transcript` | — | — | — | —
`test_vtt L27–31` | — | — | `len, parse_transcript` | — | — | — | —
`test_bom_and_hours L34–39` | `tmp_path` | — | `parse_transcript, path.write_bytes` | — | — | — | —
`test_invalid L55–59` | `tmp_path, suffix, content` | — | `parse_transcript, path.write_text, pytest.mark.parametrize, pytest.raises` | — | — | — | —
`test_interval L65–69` | `start, end` | — | `TranscriptSegment, float, pytest.mark.parametrize, pytest.raises` | — | — | — | —
`test_invalid_tail_is_atomic L72–79` | `tmp_path` | — | `VideoFAQ, launch.read_bytes, path.write_bytes, pytest.raises, rag.get_video, rag.ingest_transcript, rag.search` | — | — | — | —
`test_duplicate_and_persistence L82–92` | `tmp_path` | — | `VideoFAQ, pytest.raises, rag.get_video, rag.ingest_transcript, rag.search` | — | — | — | —
`test_retrieval L95–109` | — | — | `VideoCitation, VideoFAQ, pytest.raises, rag.ingest_transcript, rag.search` | — | — | — | —
`test_accents_and_symbols L112–121` | `tmp_path` | — | `VideoFAQ, len, path.write_text, rag.ingest_transcript, rag.search` | — | — | — | —
`test_markup_and_speakers L124–142` | `tmp_path` | — | `VideoFAQ, parse_transcript, path.write_text, rag.get_chunks, rag.ingest_transcript, rag.search` | — | — | — | —
