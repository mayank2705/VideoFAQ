# Architecture and operating boundaries

A modular monolith keeps one typed ingestion and retrieval implementation. The default local installation needs Pydantic, Python and SQLite with FTS5. The enterprise design is a migration path. Only the components marked implemented below have executable code.

## Before and after

```mermaid
flowchart LR
 CLI --> Facade
 Python --> Facade
 Facade --> Media
 Facade --> Parser
 Media --> Group
 Parser --> Group
 Group --> SQL[(SQLite)]
 Facade --> FastEmbed --> Store
 SQL --> Search
 Store --> Search --> Citation
```

```mermaid
flowchart LR
 Clients --> Gateway[Proposed TLS, identity and quotas]
 Gateway --> HTTP[Optional FastAPI] --> Library
 Worker[Optional worker] --> Library
 CLI --> Library
 Library --> TenantDB[(Per-tenant SQLite today)]
 Library --> Vector[(Dedicated vector collection)]
 Library --> Review[Optional LangGraph review]
 Review --> Memory[(Separate checkpoints)]
 TenantDB -. larger shared deployments .-> PG[(Proposed PostgreSQL and RLS)]
```

## Component dependencies

```mermaid
flowchart TD
 service --> api
 jobs --> api
 workflow --> api
 cli --> api
 api --> config
 api --> answers --> memory[Memory or selector protocols]
 api --> media
 api --> subtitles
 api --> chunking
 api --> indexing --> embeddings
 indexing --> stores
 api --> search --> stores
 search --> storage
 storage --> models
 search --> retrieval[Diagnostics and reranking]
 benchmarks --> api
```

Settings validates before opening files. Domain records enforce intervals. Ingestion is the only model-backed write path. Search reads passage indexes and selects timestamps from source cues. Optional selectors can choose a quote index only. There is no code execution from a transcript. The HTTP app exposes bounded synchronous reads with separate SQLite connections. A queue worker uses a dedicated connection and leases jobs. Tracing is per request through explain. Transport logging, rate limiting, fleet monitoring, provider isolation and SSO remain deployment concerns.

## Ingestion

```mermaid
sequenceDiagram
 participant J as Worker or CLI
 participant A as VideoFAQ
 participant D as SQLite
 participant E as Embedder
 participant V as VectorStore
 J->>A: trusted file and ID
 A->>A: hash, parse or transcribe, chunk
 A->>D: metadata, cues, words and FTS
 opt configured
 A->>E: passage batches
 E-->>A: vectors
 A->>V: upsert with model key
 A->>E: cue windows
 A->>D: cue vectors and completion
 end
 A-->>J: document or per-file report
```

## Retrieval

```mermaid
sequenceDiagram
 participant C as Caller
 participant H as HTTP
 participant R as Library
 participant S as Scoped stores
 C->>H: token and query
 H->>R: fixed collection and allowed IDs
 R->>S: intersection with requested scope
 S-->>R: ranked candidates
 R->>R: fuse, locate line, deduplicate, optional rerank
 R-->>H: typed hits
 H-->>C: results
```

The sample HTTP service uses BM25. Inject model providers into a trusted Python process for semantic mode. Never accept database paths, SDK credentials or arbitrary provider names from HTTP callers.

## Review and memory

```mermaid
sequenceDiagram
 participant U as Application
 participant G as Graph
 participant A as ask
 participant M as Session history
 participant H as Reviewer
 U->>G: fresh scoped thread
 G->>A: question and scope
 A->>M: optional previous questions
 A->>A: retrieve and verify exact cues
 A->>M: bounded question history
 A-->>G: quote or insufficient evidence
 opt review enabled and cited
 G->>H: interrupt with citation
 H-->>G: explicit resume decision
 end
 G-->>U: final state
```

`workflow.State` is a TypedDict describing keys at type-check time. Each step returns updates. Single writer per field requires no reducer. Classification and refinement have no validated benefit here. Validation, contextualization of simple pronouns, scope selection, reranking, evidence and citation checks, memory and final formatting run inside ask/search. Only the optional selector may call a generative model. Version prompts in AnswerSettings. Call count is bounded by min(max_calls,retries+1). A monotonic deadline and remaining output budget go to the provider. Timeouts are cooperative, external providers must enforce transport and spend limits. Failure falls back to deterministic evidence. No autonomous actions. For consequential downstream work require completed review, approved=True, current authorization and fresh evidence. Never release an interrupted draft as final.

```python
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from videofaq.workflow import build_graph

graph = build_graph(app, review=True, checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "unique-request-7"}}
state = graph.invoke({"question": "payment gateway"}, cfg)
if state.get("__interrupt__"):
    state = graph.invoke(Command(resume=False), cfg)
```

No cycles. Resume re-enters review only. A [LangGraph checkpointer](https://docs.langchain.com/oss/python/langgraph/persistence) stores execution state per thread. InMemorySaver loses state on exit. Inject a compatible durable saver to survive process restarts. SQLiteMemory stores questions separately from graph state and searchable transcripts. Scope includes collection identity, version, video IDs and a caller-supplied session. Bind session and thread IDs to an authenticated principal. Checkpoints and questions need deletion policies.

Approach | When justified | Cost or failure
---|---|---
Deterministic pipeline | default lookup and direct quotation | limited inference and conservative abstention
Conditional graph | review, pause and resume | versioned checkpoints and trusted resume
Supervisor | independently selectable tools with conflicting policies | extra routing calls, no such requirement yet
Planner/executor | variable-length investigations | budgets and nontermination risk
Multiple agents | independent tool or trust domains | duplicated context, reconciliation and access checks

## Data and deployment

```mermaid
erDiagram
 VIDEOS ||--o{ SEGMENTS : contains
 SEGMENTS ||--o{ WORDS : times
 VIDEOS ||--o{ CHUNKS : groups
 CHUNKS ||--|| CHUNK_INDEX : rowid
 CHUNKS ||--o| VECTORS : local
 SEGMENTS ||--o| SEGMENT_VECTORS : windows
 EMBEDDING_MODELS ||--o{ VIDEOS : signature
 COLLECTION ||--o{ VIDEOS : versions
```

The last two edges are logical. Passage IDs refer to cue lists via JSON. Queue and memory are separate databases.

```mermaid
flowchart TD
 Browser --> Proxy[Proposed TLS and identity]
 Proxy --> API[ASGI workers]
 API --> Volume[(Tenant volumes)]
 Jobs[Trusted producers] --> Q[(SQLite job DB)] --> Worker
 Worker --> Volume
 Worker --> VS[(Optional vector store)]
 API -. proposed .-> Collector[Metrics and traces]
 API -. proposed .-> Pool[PostgreSQL pool]
```

Technology | Problem and gap | Simpler alternative | Trigger, overhead and outage
---|---|---|---
FastAPI and ASGI | CLI cannot serve an HTTP client | call Python | optional now, authenticate and bound concurrent work. Stop accepting traffic if DB unavailable.
SQLite leases | synchronous caller cannot resume after crash | rerun directory import | optional now, one host and lock contention. Restart worker after lease.
Postgres and pool | one writer limits multi-host workloads | SQLite per tenant | migrate source of truth only after contention measurements. Requires migrations, backups, policies and fail-closed downtime.
pgvector or remote SDK | shared vector workloads exceed local scans | local NumPy or FAISS | adapters implemented. Manage namespaces, network, eventual consistency and remote deletion. Explicit BM25 fallback on the same scope.
Redis | repeated expensive shared results | disabled cache or instance-local query vectors | proposed only after measured reuse. TTL, invalidation and eviction. Bypass on failure.
LangGraph | interrupted human review | synchronous ask | optional now. Checkpointer operations and upgrades. Fail closed on failed review.
Observability collector | local diagnostics cannot aggregate fleet latency | aggregate timings offline | proposed when service runs continuously. Drop telemetry under pressure, strip content.
Containers and durable broker | heterogeneous deployment, multi-host delivery | isolated environment and SQLite worker | proposed on multi-host demand. Image scanning, health checks, redelivery and idempotency needed. Queue until recovery.

No shared result cache exists. A future key should digest tenant, user/authorization version, sorted allowed IDs, collection ID/version, query, resolved query options, model revision, reranker, prompt and conversation version. Invalidate on replacement, access change and deletion. Never cache unverified grants. Use one connection per thread. Move blocking inference to a bounded worker before introducing asynchronous handlers.
