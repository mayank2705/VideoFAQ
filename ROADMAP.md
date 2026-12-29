# Roadmap

## Implemented in milestone 1

SRT and WebVTT ingestion, cue timestamps, SQLite metadata and transcripts, lexical search, video citations, Python API and CLI.

## Implemented in milestone 2

Local files and directories, optional Faster-Whisper CPU INT8 and OpenAI Whisper adapters, segment timestamps and optional word timings.

## Implemented in milestone 3

Passages with metadata and keywords, BM25 and vector search, a search benchmark, resumable imports, replacement and deletion, and vector stores for Azure AI Search, Qdrant, Chroma and pgvector.

## Local changes under review

The working tree adds versioned indexing, retrieval modes and explanations, configurable providers, experimental cited quotes, session history, review, queue and API. [Progress and evidence](docs/IMPLEMENTATION_PROGRESS.md) distinguish verified paths from external integrations.

## Planned work

The sequence may change with feedback. Each milestone should deliver a tested workflow. VideoFAQ targets English recordings.

1. **Answers** — Evaluate abstention, conflicting evidence and real provider behavior before expanding beyond extractive quotes.
2. **FAQs** — Automatic FAQ drafts, merging of duplicates, human approval and updates when a video changes.
3. **Production use** — Access groups on passages, more embedding providers, a live Azure test and production API hardening.
4. **Release** — PyPI package, web demo and published benchmark.
5. **Richer inputs** — Speaker identification, optional OCR and visual frame understanding.
6. **Ecosystem** — LangChain and LlamaIndex integrations.
