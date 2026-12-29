# Trace a request from Python to SQLite

Paths are relative to `src/videofaq`. Line numbers reference the [pre-edit snapshot](01-current-codebase-analysis.md). For current line links use the [module guides](codebase/index.md). Every path is synchronous. Put the breakpoint on the first executable line inside the named function.

## Import and open

`python -m pip install -e .` reads pyproject.toml and invokes Hatchling, which installs an editable package and a `videofaq` script pointing to `cli.main`. Python consults its module cache, import finders and environment search paths. The source checkout alone is not normally on the path under a src layout. `from videofaq import VideoFAQ` executes `__init__.py` once per interpreter and binds the exported class. `__all__` governs wildcard exports. It does not instantiate providers.

`api` loads chunking, embeddings, media, models, search, storage, stores (including all adapter definitions), subtitles and text. The final version adds answers, config, indexing, retrieval and selector. They initialize constants, regex-related helpers, Pydantic classes and small immutable defaults. The optional API, worker and graph modules are separate. No SQLite connection, SDK client, NumPy, inference, downloads or API calls on import. A module shadowed by a local file or missing Pydantic fails here. Inspect `videofaq.__file__` and `sys.executable`.

`VideoFAQ("video.db")` enters api.VideoFAQ.__init__ L31. Originally this selected settings, opened storage.TranscriptStore L19, ran _prepare L28 and built missing chunks via unchunked L181. Today it first resolves Settings and validates injected objects. A missing directory fails at connect, an unsupported schema fails before upgrade. Schema creation and migration take a writer lock. Even a read-oriented open can migrate. Default creates no vector engine. With an embedder, a local store shares that connection unless another is supplied. Eager loading is opt-in. `__enter__` returns self and `__exit__` closes even after exceptions. Close caller-owned clients separately.

```mermaid
sequenceDiagram
 participant P as Python
 participant V as VideoFAQ
 participant S as TranscriptStore
 participant D as SQLite
 P->>V: import class definitions
 P->>V: construct with path
 V->>S: connect and prepare
 S->>D: check version and foreign keys
 opt legacy database
 S->>D: migrate and rebuild FTS
 V->>S: backfill missing passages
 end
 P->>V: exit context
 V->>S: close
```

## File ingestion

Step and breakpoint | Input → output and next call | Inspect on failure
---|---|---
api.VideoFAQ.ingest_transcript L57 | launch.srt + launch → VideoDocument with filename and title → parse_transcript | Record rejects blank ID before persistence.
subtitles.parse_transcript L32 | UTF-8 with optional BOM → blocks. SRT uses optional number and comma milliseconds. VTT needs WEBVTT, optional label, period milliseconds and ignores settings or NOTE/STYLE/REGION. No plain text. | Inspect suffix, header, block, timing and invalid tail.
subtitles._seconds L10, _clean L23 | `00:00:12,250` → 12.25. Join lines, strip markup, unescape HTML and extract one VTT voice → TranscriptSegment #2 ends at 17.8. | _Interval.check_interval L30 rejects reversed or nonfinite times. Empty cues skipped.
api._file_hash L293 → _save L218 | SHA-256 of source bytes → segments, metadata, words and replacement flag. Final code hashes before parsing to skip identical explicit replacements. | Avoid changing the file during import. Duplicate ID still errors by default.
chunking.build_chunks L36 → _group L67 → _tail L94 | Sort by time then ID. Defaults 45 s, pause 2 s after 20 s, up to 10 s overlap, 200 words. A long cue survives intact. | Check fresh, full and paused. First launch chunk has IDs 1,2,3.
_keywords L111 → _candidates L136, _chunk_id L62 | Count singles and pairs, reward rarity across video, avoid repeated terms. Hash ID + position → deterministic hexadecimal key. | Position can be reused after edits. Do not cache solely by key.
storage.TranscriptStore.add L54 → _add_chunks L102 | Insert videos, segments, optional words, serialized passage metadata and FTS rows. | Constraint error rolls back SQLite. Deletion explicitly removes dependent rows.
api._index L240 → indexing.index_video today | No embedder → done. Otherwise batch title + newline + passage, then a window per cue. Store vectors and record completion. | Check dimensions and sync marker. Remote upload can leave durable text and partial vectors.

```mermaid
flowchart LR
 S[SRT or VTT] --> Parse --> Cues
 M[Local MP4] --> Decode --> Cues
 Cues --> Group --> SQLite --> FTS5
 SQLite --> Optional{Embedder}
 Optional -->|yes| Passages --> Backend
 Optional -->|yes| Windows --> SQLite
 Optional -->|no| Ready
```

## Media

api.ingest_media L80 → media.media_files L25 checks file type or sorts directory files. For `team/demo.mp4` use the relative path in directory mode. Hash before decode. An unchanged ID skips transcription and retries incomplete indexing. Changed bytes require replacement. Speech configuration changes now prompt explicit retranscription where recorded. Stop at `provider.transcribe` with the selected language, model and word flag.

Default FasterWhisper._engine L70 constructs WhisperModel(base.en, cpu, int8) on first use. FasterWhisper.transcribe L79 passes the original path to the SDK, which decodes audio through [PyAV](https://github.com/SYSTRAN/faster-whisper). No intermediate WAV. Voice filtering reduces silence errors. Consume the segment iterator inside the call, map start/end and omit zero-length words via _word L61. IndexError at initial transcription maps to missing audio. The alternative OpenAIWhisper._engine L121 loads local weights. Its transcribe L128 requires ffmpeg on PATH and maps dictionaries with fp16 disabled. No speech API request. Both can fetch missing weights. The original adapters forced CPU. Settings now allow device selection and Faster-Whisper batching. Set a multilingual model and language=None for provider detection. Check result.language, then fall back to requested language.

An example SpeechSegment("Payment failed", 2, 4) becomes a one-based TranscriptSegment plus optional WordTimestamp("Payment", 2.1, 3). Silent media can create a video with no cues. From _save the path is identical to subtitles. One file raises chained errors. Directory mode collects failures and continues. Restart with the same directory. A model failure before replacement leaves the previous video intact. No speaker diarization, OCR, frame analysis or cross-store transaction.

## Question

For `What happens if the payment gateway fails during deployment?` use api.search L191 then search.search L18. In the original working tree text.content_words L25 → words L21 yields distinct terms `payment gateway fails during deployment` after English stopword removal. Raw query goes to embed_query if enabled. Today VideoFAQ.search also validates limits, resolves mode, intersects the server allowlist with requested videos, and optionally caches the query vector. Empty scope skips retrieval.

```mermaid
sequenceDiagram
 participant User
 participant API as VideoFAQ
 participant R as search.search
 participant DB as TranscriptStore
 participant V as VectorStore
 User->>API: search(question, top_k=5)
 API->>R: options, scope, optional query vector
 R->>DB: match quoted OR terms by BM25
 alt lexical only
 R->>DB: highlight and select spoken line
 else hybrid
 R->>V: nearest passages within scope
 R->>DB: coverage and closest window for fused shortlist
 end
 R->>DB: segments by original ID
 R-->>API: deduplicated SearchResult list
 API-->>User: optional reranking and diagnostics
```

In storage.match L212 inspect MATCH expression, bound JSON filter, ordered BM25 values and limit 20. In lexical _spoken L105 inspect highlight L282 and distinct hits by cue. The launch line wins on payment and gateway. With vectors inspect FastEmbedder.embed_query L36, LocalStore.search L28, rank sums, coverage L230 and closest L264. In _results L72 inspect duplicates and segments L194. The lexical example returns launch#2 at 12.250–17.800. `hit.citation` validates a VideoCitation and `hit.deep_link` constructs a timestamp if a source URL exists. A remote-only result falls back to a passage interval and first ID. It cannot supply verified local evidence to ask. `ask` now rereads original cues, checks support and returns the verbatim quote or an abstention. See [math](03-retrieval-and-embeddings.md).
