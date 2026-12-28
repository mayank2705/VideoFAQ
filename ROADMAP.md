# Roadmap

## Implemented in milestone 1

SRT and WebVTT ingestion, cue timestamps, SQLite metadata and transcripts, lexical search, video citations, Python API and CLI.

## Implemented in milestone 2

Local files and directories, optional Faster-Whisper CPU INT8 and OpenAI Whisper adapters, segment timestamps and optional word timings.

## Planned work

The sequence may change with feedback. Each milestone should deliver a tested workflow.

1. **Collection management** — Incremental ingestion, caching and document and video version management.
2. **Retrieval** — Temporal and semantic chunking, parent-child retrieval, Sentence Transformer embeddings, FAISS vector search, BM25 and hybrid ranking with reciprocal rank fusion.
3. **Evidence quality** — Timestamp localization, evidence-grounded citations and retrieval and citation evaluation.
4. **FAQs** — Optional LLM providers, automatic FAQ generation and human approval.
5. **Applications** — FastAPI integration and a Streamlit demo.
6. **Richer inputs** — Speaker identification, multilingual processing, optional OCR and visual frame understanding.
7. **Ecosystem** — LangChain and LlamaIndex integrations.
