# Changelog

## 0.1.0 (unreleased)

- Added typed settings, explicit configuration loading, dependency injection, retrieval modes and diagnostics. Restored the cue-level keyword baseline.
- Added schema 2, revision and dimensionality checks, transactional local rebuilds, FAISS and scoped filters. Back up before opening an old file.
- Added experimental extractive answers, bounded session history, review, trusted local jobs, HTTP examples and cue-level evaluations.

- Added overlapping passages with title, time range, speakers, keywords and links to the moment.
- Added BM25 keyword search with English word endings, and optional search by meaning with local embeddings.
- Added vector stores for Azure AI Search, Qdrant, Chroma and PostgreSQL with pgvector.
- Added `sync`, `delete_video`, `videos`, `get_chunks`, `replace=True` and matching CLI commands.
- Added a search benchmark with labelled English questions.
- Changed `ingest_media` to return an `IngestReport`, skip unchanged files and continue after a failed file in a directory.
- Changed the default language to English and the default Whisper model to `base.en`, with voice detection in Faster-Whisper.
- Changed `SearchResult.score` from a word count to a ranking value.
- Fixed inline markup in subtitles, silent recordings and the error for files without an audio track.
- Added local media ingestion from Python and the CLI with optional Faster-Whisper CPU INT8 and OpenAI Whisper providers.
- Added optional word timestamps in a separate SQLite table compatible with existing transcript databases.
- Added local SRT and WebVTT ingestion, SQLite storage, lexical search and timestamp citations.
- Added a Python API, CLI and synthetic examples.
