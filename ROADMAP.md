# Roadmap

## Implemented in milestone 1

SRT and WebVTT ingestion, cue timestamps, SQLite metadata and transcripts, lexical search, video citations, Python API and CLI.

## Planned work

The sequence may change with feedback. Each milestone should deliver a tested workflow.

1. **Local media** — Ingest files and directories with optional Faster-Whisper CPU INT8 transcription. Add an OpenAI Whisper adapter and support segment and word timestamps.
2. **Collection management** — Incremental ingestion, caching and document and video version management.
3. **Retrieval** — Temporal and semantic chunking, parent-child retrieval, Sentence Transformer embeddings, FAISS vector search, BM25 and hybrid ranking with reciprocal rank fusion.
4. **Evidence quality** — Timestamp localization, evidence-grounded citations and retrieval and citation evaluation.
5. **FAQs** — Optional LLM providers, automatic FAQ generation and human approval.
6. **Applications** — FastAPI integration and a Streamlit demo.
7. **Richer inputs** — Speaker identification, multilingual processing, optional OCR and visual frame understanding.
8. **Ecosystem** — LangChain and LlamaIndex integrations.
