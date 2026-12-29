# VideoFAQ

Search a recording by what people said. VideoFAQ is a Python library and CLI that turns subtitles or speech into searchable passages, then points you to the original line and timestamp.

> **What happens if the payment gateway fails during deployment?**
>
> “A payment gateway failure will pause the rollout.”
>
> [Launch meeting, cue 2](examples/launch.srt#L5-L8) · **00:12.250–00:17.800**

The default search runs offline using SQLite FTS5 and BM25. Pydantic is the only direct runtime dependency. Transcription, embeddings, reranking and hosted services are optional.

[Quick start](#quick-start) · [Start with a video](#transcribe-local-media) · [Architecture](#architecture) · [Search modes](#search-modes) · [Providers](#providers-and-storage) · [Benchmarks](#benchmarks) · [Developer guides](#developer-guides)

## Quick start

Use Python 3.11 or later with SQLite FTS5. From the repository root in PowerShell, install from this checkout and run the [offline demo](examples/demo.py).

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python examples/demo.py
```

With uv, use `uv venv --python 3.11` and `uv pip install -e .`, then activate the environment. The demo imports two synthetic transcripts into a temporary database, reopens it and searches for `payment gateway failure`.

```text
launch [12.250-17.800s] A payment gateway failure will pause the rollout.
training [8.500-12.000s] Verify the payment reference before issuing a refund.
```

**Already have an MP4 or WebM?** [Pass the video directly to `ingest_media()`](#transcribe-local-media). VideoFAQ can transcribe, chunk and embed it in one call. No subtitle file is required.

### Search and ask in Python

`search()` returns ranked moments. Each hit includes the matching line, its surrounding passage, and a citation. The experimental `ask()` method checks the original cues and returns a direct quote or abstains. It works without an LLM.

```python
from videofaq import VideoFAQ

with VideoFAQ(":memory:") as app:
    app.ingest_transcript("examples/launch.srt", video_id="launch")
    app.ingest_transcript("examples/training.vtt", video_id="training")

    hits = app.search("payment gateway failure", top_k=2, explain=True)
    print(hits[0].text, hits[0].citation)
    print(hits.diagnostics.algorithm)  # bm25

    reply = app.ask("What happens if the payment gateway fails during deployment?")
    print(reply.answer, reply.citations)
    print(app.ask("What is the refund deadline?").answer)  # Insufficient evidence.
```

The training video mentions a refund but gives no deadline. A relevant search result can still leave a question unanswered. Check the citation before relying on a quote.

### Keep a collection with the CLI

Start with a fresh `demo.db`. Each command opens the same file. On subsequent runs, skip the two imports or use `--replace` to replace a recording deliberately.

```powershell
videofaq --db demo.db ingest examples/launch.srt --video-id launch --title "Launch meeting"
videofaq --db demo.db ingest examples/training.vtt --video-id training
videofaq --db demo.db search "payment gateway failure" --top-k 2 --explain
videofaq --db demo.db ask "What happens if the payment gateway fails during deployment?"
videofaq --db demo.db info
```

Use `--video-id launch` on search or ask to narrow the scope. `--explain` writes diagnostics to stderr. Use `videofaq --db demo.db list` to inspect recordings and `videofaq --db demo.db delete launch` to remove one.

> **Upgrading an existing database?** Opening an older file can migrate it to schema 2. [Back up the database and test migration on a copy](docs/index-migration.md) before switching versions.

## Architecture

### Ingestion and indexing

A **cue** is one timed line of speech. A **passage** groups neighboring cues so retrieval can use their context. SQLite keeps the original cues, words when available, passage metadata and text index, even when an external service stores the passage vectors.

```mermaid
flowchart TD
    Subs[SRT or WebVTT] --> Parse[Parse text and timestamps]
    Media[MP4, WebM or other local media] --> Decode[Decode audio track] --> Speech[Transcribe speech with timestamps]
    Parse --> Cues[Timed cues]
    Speech --> Cues
    Cues --> Group[Group cues into passages]
    Cues --> DB[(SQLite)]
    Group --> DB
    DB --> FTS[FTS5 text index]
    Group -. optional .-> Passages[Embed passages]
    Cues -. optional .-> Windows[Embed cue windows]
    Windows --> DB
    Passages --> Local[SQLite vectors or FAISS]
    Passages --> Remote[External vector store]
```

By default, passages target up to 45 seconds and 200 words. Long pauses can introduce boundaries. A single oversized cue stays intact. The [chunking guide](docs/chunking-strategies.md) covers overlap, token limits, speaker changes and semantic boundaries.

### From a question to a citation

The diagram shows hybrid search. BM25 and semantic modes each use one candidate source. The optional cross-encoder reorders passages after VideoFAQ selects a moment within each passage.

```mermaid
flowchart TD
    Q[Question] --> Scope[Apply video scope and filters]
    Scope --> Lex[SQLite BM25]
    Scope --> Embed[Embed query]
    Embed --> Dense[Vector search]
    Lex --> Fuse[Reciprocal rank fusion]
    Dense --> Fuse
    Fuse --> Locate[Score cue windows and select timestamps]
    Locate --> Unique[Deduplicate moments]
    Unique -->|default| Top[Top k results]
    Unique -->|optional| Rank[Local or custom reranker]
    Rank --> Top
    Top --> Search[Search results with citations]
    Top --> Check[Check original cues for supporting evidence]
    Check --> Ask[Quote with citation or abstain]
```

[Follow a request through the source](docs/02-current-execution-flow.md) or explore the [component, database and deployment diagrams](docs/04-enterprise-architecture.md). The architecture guide separates the working library from proposed infrastructure.

## Search modes

| Mode | How it ranks | When to use it |
| --- | --- | --- |
| `bm25` | SQLite FTS5 ranks passages, then matching words identify a cue | Default for names, codes and exact terminology |
| `keyword` | Counts distinct matching words in each cue with a full scan | Compare against the original baseline |
| `semantic` | Retrieves passage vectors and scores the closest cue windows | Try paraphrases with a configured embedder |
| `hybrid` | Combines BM25 and vector ranks, then scores cue similarity and word coverage | Search across exact terms and paraphrases |
| `auto` | Chooses BM25 without an embedder and hybrid with one | Default behavior of `VideoFAQ` |

Use `search(..., mode="bm25")` to override the mode for one query. `explain=True` exposes candidate scores, applied filter counts, selected timestamps, cache status and latency. BM25, cosine similarity, fusion and reranker scores use different scales. See the [worked ranking examples](docs/03-retrieval-and-embeddings.md).

### Enable local hybrid search

Install the model extra and index the CLI collection created above. The first run can download the English `BAAI/bge-small-en-v1.5` model, about 67 MB. Inference runs locally on CPU by default.

```powershell
python -m pip install -e ".[embeddings]"
videofaq --db demo.db sync
videofaq --db demo.db search "Which outage causes deployment to stop?" --mode hybrid
```

**Check the timestamp.** In the sample run above, hybrid search returned the launch meeting but pointed to cue 1 at 2.00 seconds. The matching line is cue 2 at 12.25 seconds. Neighboring windows can share the same evidence. Reranking changes passage order and leaves the selected cue unchanged. The [configuration example](#configure-or-extend-the-library) shows how to test isolated cues.

The CLI's `--semantic` flag enables the embedder and retains hybrid behavior. Use `search --mode semantic` for vector-only candidates.

### Choose a reranker

Reranking is disabled by default. Pass `CrossEncoder()` to score query–passage pairs locally with `Xenova/ms-marco-MiniLM-L-6-v2`. Its weights download separately on first use. The example reuses `demo.db` and lets you compare scores before and after reranking.

```python
from videofaq import CrossEncoder, FastEmbedder, VideoFAQ

with VideoFAQ("demo.db", embedder=FastEmbedder(), reranker=CrossEncoder()) as app:
    app.sync()
    results = app.search("payment gateway failure", explain=True)
    for hit in results:
        print(hit.video_id, hit.start_time, hit.score, hit.rerank_score)
```

**Azure AI Search currently supplies vector candidates only.** VideoFAQ runs BM25 in SQLite and combines the ranks locally. The [Azure adapter](src/videofaq/stores/azure.py) defines a semantic configuration, but its queries do not invoke Azure native hybrid search or Azure Semantic Ranker. Selecting Azure as the store does not enable reranking. You can pair it with the local cross-encoder or inject a [custom reranker](docs/provider-interfaces.md).

## Providers and storage

Install just the extras you use. For example, `python -m pip install -e ".[embeddings,qdrant]"` combines local embeddings with a Qdrant client.

| Component | Extra | Configuration | Verification |
| --- | --- | --- | --- |
| SQLite text search | Core | `VideoFAQ("demo.db")` | Offline tests and demo |
| SQLite exact vectors | `embeddings` for FastEmbed | `embedder=FastEmbedder()` | Real BGE and synthetic vectors |
| FAISS exact vectors | `faiss` plus embedder | `vector_backend="faiss"` | Local CPU, rebuilt from SQLite blobs |
| Qdrant | `qdrant` plus embedder | `store=QdrantStore(client, collection)` | In-process client |
| Chroma | `chroma` plus embedder | `store=ChromaStore(client, collection)` | Contract tests available, skipped in latest local run |
| PostgreSQL + pgvector | `pgvector` plus embedder | `store=PgVectorStore(connection, table)` | Requires a disposable test database |
| Azure AI Search | `azure` plus embedder | `store=AzureAISearchStore(endpoint, credential, index)` | Simulated REST service |
| Hosted embeddings | `openai` | `embedding_provider="openai"` | Mock client only, live requests can incur charges |

For external stores, supply credentials through the SDK and close caller-owned clients. A remote store receives passage text and metadata. Use separate collections per tenant and model. Read [storage behavior](docs/vector-databases.md) and [security guidance](SECURITY.md) before sending data to a service.

<details>
<summary>Example · Upload a synthetic recording to Azure AI Search</summary>

Install `.[embeddings,azure]` and provide `AZURE_SEARCH_ENDPOINT` and `AZURE_SEARCH_KEY` through the environment. Run this only against an authorized test service. It writes to a remote index and can incur charges.

```python
import os
from contextlib import closing

from azure.core.credentials import AzureKeyCredential
from videofaq import AzureAISearchStore, FastEmbedder, VideoFAQ

store = AzureAISearchStore(
    os.environ["AZURE_SEARCH_ENDPOINT"],
    AzureKeyCredential(os.environ["AZURE_SEARCH_KEY"]),
    index="videofaq-demo",
)
with closing(store), VideoFAQ(":memory:", embedder=FastEmbedder(), store=store) as app:
    app.ingest_transcript("examples/launch.srt", video_id="launch")
```

The local in-memory database closes at the end of the example. The remote index persists. For ongoing use, choose a dedicated SQLite file, keep the same store configuration and call `app.sync()` to index existing transcripts.

</details>

### Configure or extend the library

Use typed settings for repeatable experiments. Here each cue is embedded independently while passages still provide surrounding text.

```python
from videofaq import ChunkSettings, QuerySettings, Settings, VideoFAQ

settings = Settings(
    chunking=ChunkSettings(context_window=0),
    query=QuerySettings(top_k=3, candidates=30),
)
with VideoFAQ(":memory:", config=settings, embedding_provider="local") as app:
    app.ingest_transcript("examples/launch.srt", video_id="launch")
    hit = app.search("payment gateway failure")[0]
    print(hit.start_time, hit.end_time, hit.chunk.text)
```

- **Configuration** — `Settings.load("settings.yml")` reads YAML with the `config` extra and accepts environment overrides such as `VIDEOFAQ_QUERY__TOP_K`. See [precedence and validation](docs/configuration.md).
- **Custom providers** — Inject a transcriber, chunker, embedder, store, retriever or reranker. Run `python examples/configurations.py --backend custom` for an [offline example](examples/configurations.py).
- **Index changes** — Inspect `app.get_index_info()` and `app.plan_reindex()`. Use `sync()` for missing vectors and `reindex()` for local passage rebuilds. Changing a label alone does not pin model weights. [Migration and rollback](docs/index-migration.md) covers remote stores.

## Transcribe local media

Give `ingest_media()` a local video or audio file. The transcription provider decodes the audio track and creates timed speech segments. VideoFAQ stores the transcript in SQLite, groups the segments into passages and builds the BM25 index. With an embedder configured, the **same call** generates passage and cue-window vectors. You can search immediately.

Supported video extensions are `.mp4`, `.webm`, `.mkv`, `.mov` and `.avi`. Audio inputs include `.wav`, `.mp3`, `.flac`, `.m4a` and `.ogg`. The file must contain a decodable audio track. VideoFAQ searches speech and does not analyze on-screen text or silent frames.

### Video to hybrid search in Python

```powershell
python -m pip install -e ".[faster-whisper,embeddings]"
```

Replace `meeting.mp4` with a local recording. The first run can download both models.

```python
from videofaq import VideoFAQ

with VideoFAQ("meetings.db", embedding_provider="local") as app:
    report = app.ingest_media("meeting.mp4", video_id="meeting", word_timestamps=True)
    cues = app.get_transcript("meeting")
    passages = app.get_chunks("meeting")
    print(len(cues), "timed cues,", len(passages), "passages")

    for hit in app.search("payment gateway", video_ids=["meeting"]):
        print(hit.start_time, hit.end_time, hit.text)
```

`get_transcript()` reads the original cues in chronological order, without overlapping passage text or another transcription run. Use `app.get_words("meeting", segment_id)` to inspect word timings. An empty transcript can indicate silence. If you only need a standalone transcription, call `FasterWhisper().transcribe(path)` with a `pathlib.Path`.

### Equivalent CLI workflow

```powershell
videofaq --db meetings.db --semantic ingest-media meeting.mp4 --video-id meeting --word-timestamps
videofaq --db meetings.db search "payment gateway" --mode hybrid --video-id meeting
```

For BM25 alone, install `.[faster-whisper]`, omit `embedding_provider` in Python or `--semantic` on CLI ingestion and use `--mode bm25`. You can add embeddings later with `sync()` without decoding the recording again.

Faster-Whisper defaults to `base.en` on CPU with INT8. For local OpenAI Whisper, install `.[whisper]`, make FFmpeg available on PATH and pass `--provider whisper`. Supply `--url` for a playback link. The URL is metadata and the input must still be a local path.

For batch ingestion, pass a directory to `app.ingest_media("recordings")` without a single video ID. The importer scans recursively, skips unchanged recordings and reports per-file errors in `report.failed`. The [local worker](examples/worker.py) can process trusted files in the background. The sample HTTP service exposes search and answers only. See the [media example](examples/media.py) and [input guide](docs/usage.md).

## Benchmarks

On five synthetic English transcripts, hybrid search retrieved the correct passage first for **24 of 25 paraphrases**. It also returned results for all six questions with no supporting evidence. Check evidence before treating a hit as an answer.

| Development questions | BM25 first / top 5 | BGE hybrid first / top 5 |
| --- | ---: | ---: |
| 19 with shared words | 100% / 100% | 95% / 100% |
| 25 paraphrases | 32% / 56% | 96% / 100% |

**Passage relevance and timestamp accuracy differ.** In a separate 64-question experiment, 55 questions had labelled answers. Hybrid search landed within one second on 21.8% of those with neighboring cue windows and 83.6% with `context_window=0`. Adding the cross-encoder to the latter reduced accuracy to 80.0% and increased median latency from 10.23 to 43.91 ms. These short clips informed tuning, so treat the comparison as exploratory.

On a Windows CPU laptop with 8 GB RAM, median lookup over 100,000 synthetic cues took 1.22 ms for BM25 and 520.20 ms for the full scan. This workload used unique ticket identifiers. The [benchmark report](docs/benchmarks.md) includes P95, memory, raw results, limitations and reproduction commands.

```powershell
python benchmarks/run.py
python benchmarks/run.py --semantic
python benchmarks/evaluate.py --real --cross-encoder
```

The last two commands require `.[embeddings]`. For the scale run, install `.[evaluation]` and run `python benchmarks/scale.py`. It uses synthetic vectors to measure retrieval overhead.

## Developer guides

| Goal | Start here |
| --- | --- |
| Understand the Python package | [Source modules](docs/codebase/index.md) · [Execution flow](docs/02-current-execution-flow.md) |
| Compare settings and providers | [Configuration examples](docs/configuration-examples.md) · [Provider contracts](docs/provider-interfaces.md) · [Custom providers](docs/custom-providers.md) |
| Diagnose a poor result | [Retrieval strategies](docs/retrieval-strategies.md) · [Debugging guide](docs/06-debugging-and-rca.md) |
| Run optional workflows | [Session history](examples/chat.py) · [Local worker](examples/worker.py) · [FastAPI example](examples/server.py) · [LangGraph review](docs/04-enterprise-architecture.md#review-and-memory) |
| Review project decisions | [Architecture decisions](docs/adr/) · [Implementation progress](docs/IMPLEMENTATION_PROGRESS.md) · [Roadmap](ROADMAP.md) |

The optional API (`api` extra), review graph (`agents` extra), session history and local job queue are experimental. Production identity management, distributed scheduling, cloud validation and automated FAQ generation remain open. English is the primary evaluation language. Hindi and Hinglish quality is unverified.

## Contributing

Use synthetic inputs and keep private recordings, credentials, databases and model weights out of Git. From the repository root, run the following checks.

```powershell
python -m pip install -e ".[dev]"
python -m pytest -q -rs
ruff check .
ruff format --check .
python examples/demo.py
videofaq --help
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for store tests and the [manual testing guide](docs/05-manual-testing-guide.md) for Windows setup, diagnostics and HTTP examples.

Original project code is available under the [MIT License](LICENSE).
