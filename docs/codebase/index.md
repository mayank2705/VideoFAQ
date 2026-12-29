# Module field guide

Paths refer to the final local working tree. Each table links to the current signature, class fields, callbacks, direct operations and recommended stopping point. The import lists include deferred and type-only imports. Call sites are static hints. For runtime dispatch use the [execution guide](../02-current-execution-flow.md).

Module | Responsibility
---|---
[__init__.py](__init__.md) | Public surface
[api.py](api.md) | Collection lifecycle
[answers.py](answers.md) | Evidence and history
[chunking.py](chunking.md) | Timed passages
[cli.py](cli.md) | Shell boundary
[config.py](config.md) | Configuration policy
[embeddings.py](embeddings.md) | Vector providers
[indexing.py](indexing.md) | Versioned vector ingestion
[jobs.py](jobs.md) | Trusted local job queue
[media.py](media.md) | Speech conversion
[models.py](models.md) | Domain records
[retrieval.py](retrieval.md) | Search extensions
[search.py](search.md) | Ranking and localization
[selector.py](selector.md) | Bounded chat integration
[service.py](service.md) | Optional HTTP application
[storage.py](storage.md) | SQLite authority
[subtitles.py](subtitles.md) | Text track parsing
[text.py](text.md) | Unicode normalization
[workflow.py](workflow.md) | Optional graph
[stores/__init__.py](stores/__init__.md) | Adapter exports
[stores/base.py](stores/base.md) | Store boundary
[stores/local.py](stores/local.md) | SQLite exact cosine
[stores/faiss.py](stores/faiss.md) | Exact FAISS cache
[stores/azure.py](stores/azure.md) | Azure transport
[stores/chroma.py](stores/chroma.md) | Chroma transport
[stores/qdrant.py](stores/qdrant.md) | Qdrant transport
[stores/pgvector.py](stores/pgvector.md) | PostgreSQL vector transport

## Import legend and Python concepts

Relative imports refer to the module rows above. pathlib and os handle paths and explicit environment access. hashlib gives deterministic fingerprints, uuid identifies jobs and points, secrets compares bearer tokens. sqlite3 handles bound SQL, array packs raw floats, json encodes portable metadata and urllib.parse constructs jump links. re handles cue syntax, html decodes entities and unicodedata normalizes combining marks. collections provides ordered caches, counters and maps, heapq selects bounded winners, math handles cosine norms and logarithms. time supplies monotonic deadlines and elapsed durations, datetime stamps remote uploads. argparse parses shell input and sys exposes argv and stderr.

Pydantic BaseModel builds validated keyword constructors. Field constrains values, ConfigDict freezes records or rejects unknown settings and @model_validator checks cross-field invariants. A dataclass would generate initialization with less validation. @property computes an attribute on access. functools.cached_property retains the first successful engine construction. @classmethod receives the class for factory calls. typing.Self preserves subclass type. TYPE_CHECKING and postponed annotations avoid a runtime import cycle. TracebackType describes exception context. Literal constrains named choices.

A Protocol checks structural compatibility. ABC would require explicit abstract inheritance. Generic and TypeVar express a type relationship across calls. Built-in list[SearchResult] specializes a generic collection. Sequence supports ordered access, an Iterable can be looped over and an Iterator advances once. yield suspends a generator until the next item, permitting streamed matches. TypedDict documents graph keys without runtime validation. Annotated can attach reducer metadata for concurrent writers. This graph has no concurrent updates.

Dependency injection supplies concrete strategies at construction. Adapters translate foreign types. Factories choose a provider or construct a graph. TranscriptStore acts as a repository for SQL operations. __init__ initializes instance state. with invokes __enter__ and guarantees __exit__ on normal return and exceptions. contextlib.contextmanager turns a single-yield generator into that protocol. nullcontext lets external indexing avoid a misleading transaction. raise ... from ... chains underlying failures.

async def creates a coroutine function. await suspends it for other asyncio tasks. Async generators yield over time to async for. This code uses synchronous database access, inference and FastAPI routes. Only the validation response handler is async. Do not execute blocking model inference directly inside an event loop.

PyYAML parses trusted settings safely. NumPy provides native matrix multiplication, FAISS performs vector indexing, FastEmbed wraps ONNX inference, Faster-Whisper and whisper decode speech. Azure, Qdrant and psycopg are store clients. The OpenAI client is optional. FastAPI validates HTTP routes and LangGraph implements interruptible review. No SDK is required for plain local BM25.
