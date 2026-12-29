# Input and search behavior

## Direct recording ingestion

Use [the video quick start](../README.md#transcribe-local-media) to transcribe a local MP4, WebM, MKV, MOV or AVI. The same pipeline accepts WAV, MP3, FLAC, M4A and OGG. File extension checks precede decoding. The provider must support the audio codec. The speech transcript is stored as timed SQLite rows. No intermediate subtitle file is needed.

- Pass `embedding_provider="local"` or inject an embedder to generate vectors as part of ingestion. The default text index works without an embedding model.
- Read `app.get_transcript(video_id)` for the original TranscriptSegment objects and `app.get_chunks(video_id)` for passages. Silent, missing or out-of-scope videos return no cues. Use `app.get_video(video_id)` to check for an accessible recording.
- For a directory, check the report's imported, skipped and failed fields. A single-file failure raises an exception. If a file has changed, use `replace=True` to retranscribe it.

## Subtitle files and search

- Supply a UTF-8 file, optionally with a BOM. Separate cues with blank lines. Use SRT times like `00:00:02,500` or WebVTT times like `00:02.500`. A VTT header and blank line must precede cues.
- The parser supports common text cues. It joins multiline text with spaces, removes inline markup, reads the speaker from WebVTT voice tags and ignores VTT settings and NOTE, STYLE and REGION blocks. It does not validate presentation syntax. A literal `-->` in cue text is unsupported.
- Use a unique, nonblank video ID. Optional `title`, `language` and `source_url` keywords describe the recording. A `source_url` gives results a `deep_link` to the moment. `get_video(video_id)` returns a VideoDocument with the source filename, or None for an unknown ID.
- A malformed timing line, empty input or duplicate ID raises ValueError. Each recording is inserted in one transaction. Use `replace=True` to import a video again and `delete_video` to remove it.
- Segment IDs count cues from 1 in file order, independently of subtitle labels. Each result exposes `citation` with the video ID, segment ID and start and end in seconds. Overlapping cues are allowed.
- Default BM25 search ignores case, accents, English word endings and filler words. Any remaining word can match. Results are ranked with BM25.
- The explicit `keyword` mode compares Unicode term sets without stemming. `semantic` uses dense candidates alone. `auto` with an embedder chooses `hybrid`. See [search modes](retrieval-strategies.md).
- In hybrid mode, results are ordered by the similarity of their closest line, plus a small bonus for matching words. `similarity` is a cosine value. `score` only orders the results of one query. Calibrate `min_similarity` on labelled data. A cutoff can also hide correct answers.
- A local hit typically identifies one line. Remote-only passages may use the full interval and first segment ID. `chunk` holds the surrounding passage. Pass `video_ids` to search selected videos and a positive integer for `top_k`. Adjust passage lengths with `ChunkSettings`.
- Embeddings depend on their model. After changing the embedder or store, call `sync()`. It does not remove passages from the previous store.
- If an external upload fails, the transcript is kept. Use `mode="bm25"` while incomplete and call `sync()` to retry. A failed local vector write rolls back the recording.
- PostgreSQL search is exact. Azure AI Search can take a few seconds to show new passages.
- Back up before opening older databases. They are upgraded when opened. See [migration](index-migration.md). Older versions of VideoFAQ cannot add videos to an upgraded database correctly.
- Use one VideoFAQ connection per thread. The default database is video.db in the working directory. Use `:memory:` for a temporary collection.
