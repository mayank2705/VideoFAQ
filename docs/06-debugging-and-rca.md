# Root cause guide

Paths are relative to src/videofaq. Each function is a breakpoint. Follow [current source links](codebase/index.md) to the definition. Use synthetic reproductions only. The trace column refers to local diagnostics or exception state. A proposed component has no local runtime logs.

Symptom | File and breakpoint | Variables and trace | Likely cause and correction | Regression check
---|---|---|---|---
Video absent | media.py media_files → api.py VideoFAQ.ingest_media | root, files, report.failed | unsupported suffix, relative path or permission. Check resolved path. | test_bad_inputs
Empty speech | media.py FasterWhisper.transcribe | segments, VAD, language | silence or missing track. Compare known speech and VAD settings. | test_silent_recording
Wrong language | api.py VideoFAQ._speech_provider | speech.model, result.language | base.en forces English. Choose base and correct language then replace. | test_openai_whisper plus bilingual fixture
Wrong times | subtitles.py _seconds, search.py _spoken | timing, marked, segment_id | SRT separator or neighbor scored better. Compare source cue and radius 0. | test_srt, test_bom_and_hours
No matches | api.py VideoFAQ.search | terms, ids, threshold, diagnostics | empty intersection, language, threshold or no indexed content. Try scoped BM25. | test_limits_and_filter
Irrelevant hits | search.py search | scores, candidates, coverage | broad OR, short window bias or weak embedding. Compare raw trace. | test_questions
Semantic unavailable | embeddings.py FastEmbedder._engine | import error, cache, revision | missing weights or SDK. Install extra and sync offline cache. | test_missing_and_cloud
Hindi mismatch | text.py words, storage.py TranscriptStore.match | normalized terms, user_version | missing marks, English encoder or cross-script query. Upgrade FTS and test same script. | test_hindi_and_controls
Repeated embedding | indexing.py index_video | target, indexed_in, plan | changed provider name or unfinished upload. Stabilize identity and retry. | test_cache_dimensions_and_repeated_import
Vector mismatch | indexing.py checked | dimension, len(vector) | changed output or inconsistent batches. New revision then rebuild. | test_revision_and_rollback
Latency growth | stores/local.py LocalStore.search | rows, best, latency_ms | exact scan or large filters. Compare BM25, FAISS, database size. | scale.py
Duplicates | api.py VideoFAQ._save | video_id, content_hash | same bytes under two IDs. Standardize identity. | test_duplicate_and_persistence
Unsupported answer | answers.py _supported | overlap, result.status | topic overlap lacks requested fact. Add negative labels or abstain. | test_answer_and_abstention
Wrong citation | answers.py answer | hit.chunk.segment_ids, citation | overlapping or stale evidence. Compare SQLite line and revision. | test_evidence_links
Lost previous turn | answers.py SQLiteMemory.history | scope, session, history_size | scope changed or pronoun unsupported. Reuse session within same version. | test_memory
Too many calls | answers.py answer | calls, retries, cost | SDK retries or redundant selector. Disable retries or set max_calls=0. | test_budget_and_invalid_selection
Graph repeats | workflow.py build_graph and approve | thread_id, interrupt state | caller restarts instead of resume. Use Command with same config. | test_graph_review
Stale Redis | no Redis adapter, api.py VideoFAQ.search | cache, model, collection version | inspect host cache. Bypass it and compare a new app. | test_cache_dimensions_and_repeated_import
Open handle | api.py VideoFAQ.close | db, client, memory | caller retained resource. Use context managers and close external clients. | test_newer_database_is_refused
HTTP slow | service.py create_app.execute | readiness, local timing | connection setup, writer lock or model inference. Check local query first. | test_service
Worker crash | jobs.py IngestionQueue.run_one | attempts, lease, error | stale lease or changed file. Restore original or enqueue corrected file. | test_queue_recovery
Restart loses history | answers.py SQLiteMemory.__init__ | resolved path and key | memory-only DB or new collection. Preserve both databases. | test_memory
Mixed users | api.py VideoFAQ._scope, service.py execute | allowed IDs, scoped counts | shared session or wrong mapping. Stop traffic, isolate DBs and retest. | test_service, test_custom_and_rerank
RAM exhausted | embeddings.py FastEmbedder._engine, indexing.py index_video | batch_size, process RSS | concurrent models or FAISS copies. Reduce batches or use BM25. | scale.py with psutil
Container fails | packaging and service.py create_app | sys.executable, mount, file ACL | no bundled Docker setup. Match Python, installed extras and writable volume. | repeat demo inside target environment

Reproduce one failure, freeze its input and configuration, change a single variable and compare the same trace. Keep a regression test at the first boundary that allowed invalid data. Record redacted exception class, version and counts only.
