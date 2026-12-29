# VideoFAQ engineering progress

Local work on 2026-12-29, Windows Python 3.11.18, branch feat/search-core, HEAD 32f1d49 plus existing milestone 3 changes. No commits, pushes, publication, cloud calls with private data or paid inference. The historical repository milestones remain in ROADMAP.md. This ledger follows the requested sequence.

**Current status** — Local implementation and educational walkthrough verified. Enterprise integration validation and deployment hardening remain open. Use the [testing guide](05-manual-testing-guide.md) and [RCA matrix](06-debugging-and-rca.md) to reproduce checks. Read [migration](index-migration.md) before opening existing databases.

## Milestones and changed files

Phase | Outcome and verification | Remaining boundary
---|---|---
0 Audit | [Working-tree inventory](01-current-codebase-analysis.md), [execution](02-current-execution-flow.md), [algorithms](03-retrieval-and-embeddings.md). Inspected all tracked and untracked Python paths. | Static call edges are candidates. Line numbers in the inventory precede these edits.
1 Evaluation and API | tests/test_configuration.py, test_platform.py, test_extensions.py and test_evaluation.py. New config.py, public exports, pyproject extras, optional dependency and old database tests. | No exhaustive external consumer compatibility suite.
2 Lexical | Existing BM25 retained. search.py restores cue intersection. text.py and storage.py preserve combining marks and migrate FTS. Tests cover Hindi and accents. | English stemming, no translation.
3 Vectors | embeddings.py, indexing.py, storage.py, stores/local.py, faiss.py, azure.py, tests/test_stores.py. Persist model signatures, dimensions, settings, fingerprints, searchable windows and version. SQLite rollback and retry tested. | No transactional remote rebuild or automatic detection of changed weights under an unchanged identity.
4 Ranking | api.py, search.py, retrieval.py, models.py, chunking.py, media.py. Configuration, chunkers, query cache, filters, diagnostics, optional cross-encoder. Both real models exercised. | Reranking reduced first-cue accuracy in this experiment. Radius one can select the neighbor.
5 Answers | answers.py, selector.py, cli.py. Verbatim local quote, abstention and bounded optional selector. Test doubles for chat and hosted embeddings. | Limited relevance, no free-form synthesis, contradiction resolution or entailment guarantee.
6 Review | workflow.py, SQLiteMemory, examples/chat.py. Graph interrupt and rejection, persistent restart, bounded history tested. | Runtime graph checkpoint persistence needs a supplied saver. Only lightweight pronoun handling.
7 Reliability | jobs.py, examples/worker.py, local reindex and recovery tests. | One host, no heartbeat, distributed transaction or automatic remote reconciliation.
8 Service | service.py, examples/server.py, token mapping, scoped reads, health endpoints, TestClient and live loopback checks. [Design](04-enterprise-architecture.md). | No public deployment, rate limiter, shared pool, full identity system, fleet tracing, Redis or Compose.
9 Measurement | benchmarks/evaluate.py, heldout.json, synthetic.py, scale.py and four results files, examples/revision.srt. [Results](benchmarks.md). | Synthetic and exploratory. No large real-speech workload.
10 Walkthrough | [27 module guides](codebase/index.md), [interview exercises](interview-practice.md), 9 ADRs under adr/, [configuration](configuration.md), [examples](configuration-examples.md), [provider contracts](provider-interfaces.md), [extensions](custom-providers.md), [chunking](chunking-strategies.md), [vectors](vector-databases.md), [embedding choices](embedding-providers.md), [retrieval](retrieval-strategies.md), examples/configurations.py and .vscode/launch.json. | Validate further with new contributors.

Updated README, usage, SECURITY, CHANGELOG, CONTRIBUTING, ROADMAP, CI, .gitignore, .env.example, PR template and ignored DEVELOPMENT_STATE.md. Existing issue templates already request synthetic reproductions and constraints. Pre-existing work on media, subtitle parsing, stores, demos, tests and benchmark data was inspected in place.

## Execution record

- Before edits pytest hit 29 sandbox temp setup errors. Rerun 44 passed, 17 skipped. With NumPy and writable temp, 48 passed, 13 skipped. No known baseline assertion failures.
- Created isolated .venv-eval for additional optional integrations. FastEmbed used cached BGE small and a public MiniLM reranker downloaded to the ignored cache after resource checks. No hosted models invoked.
- Caught and fixed a mocked transcriber type check, an idempotent replacement bypassing external ownership, a dimension change after removing the last indexed video and a pytest entry point import discrepancy.
- Final `pytest -q` and `python -m pytest -q` with cache provider disabled both returned **82 passed, 6 skipped**. Skips were three each for Chroma and pgvector because chromadb and psycopg were absent. SQLite, FAISS, in-process Qdrant and the Azure REST imitation ran. Hosted CI was not triggered.
- Ruff check and format verification passed. git diff --check clean at verification. pip check passed. Built a wheel locally, verified all 27 Python modules and py.typed. No publication.
- Demo, installed CLI import, search, explain, ask, abstention, sync, custom retrieval, real FAISS and Qdrant examples, chat across processes, worker and HTTP loopback passed. SQLite integrity ok, no foreign key violations, two 384-wide passage vectors and six 384-wide cue vectors. The paraphrase “Which outage causes deployment to stop?” localized to launch#1 with default hybrid on the two samples, demonstrating a real timestamp error. Exact BM25 and quoted QA correctly identify launch#2 for payment gateway failure.
- Original 50-case lexical benchmark reproduced. Hybrid reproduced 96% first-passage paraphrase recall versus BM25 32%. Additional 64-case cue experiment had 21.8% hybrid first-cue accuracy within one second at radius one and 83.6% at zero. Cross-encoder reduced the latter to 80%. 21 of 22 quoted citations matched labels, 30 of 64 tasks succeeded including correct abstentions. The split informed numeric abstention fixes. Treat it as exploratory.
- 1k, 10k and 100k synthetic cues measured with real lexical search and lightweight vector doubles. BM25 P50 at 100k was 1.22 ms versus 520.20 ms for cue scan. See [report](benchmarks.md) for P95, CPU, memory and storage.

## README and staging review

The [repository guide](../README.md) now traces ingestion and hybrid search with two Mermaid diagrams, shows how to reproduce an answer and an abstention, and compares provider capabilities and benchmark limitations. Azure AI Search supplies vector candidates. Native Azure hybrid retrieval and semantic reranking are pending. The local staging scope includes source, synthetic tests and fixtures, benchmark evidence, examples, documentation and portable project configuration. Local environments, databases, credentials and model caches remain excluded.

## Direct video ingestion verification

The [video quick start](../README.md#transcribe-local-media) demonstrates direct file ingestion with transcription and embeddings enabled. Added `get_transcript(video_id)` for scoped reads of the original timed cues and offline regression tests covering MP4, WebM, restart, duplicate handling and access filtering. The suite now passes 84 tests with the same six optional skips.

A separate Windows smoke test encoded one synthetic English utterance into MP4 (H.264/AAC) and WebM (VP8/Opus). Faster-Whisper base.en on CPU and FastEmbed BGE small produced three timed cues per recording. With max_words=8 and context_window=0, the two files yielded six passages, six passage vectors and six cue vectors. Both retrieved the payment line at 2.38–4.94 s. Reopening preserved both transcripts and indexes. With default chunking, the README example grouped all three MP4 cues into one passage. These checks cover container decoding and data flow, not general speech accuracy. The fixtures remain local.

## Next engineering steps

1. Freeze a new blind split of longer, noisy and multilingual clips, label neighboring cues and multi-fact answers. Compare radius zero, radius one and a two-stage line selector before proposing a default change.
2. Run `python -m pytest tests/test_stores.py -rs` with Chroma and a disposable PostgreSQL + pgvector database. Verify new Azure schema on an authorized test service only. Keep separate tenant and model namespaces.
3. Test real speech, mocked-to-live provider transitions and cost controls only with approved inputs and budgets. Add revision-pinned artifact provisioning, outage and concurrency tests, stale-checkpoint authorization and failure reconciliation.
4. Before deployment add scoped identity, request quotas, retention, secure telemetry, durable checkpoint provisioning and operational runbooks. Review the complete local diff with the maintainer. No permission to publish is implied.
