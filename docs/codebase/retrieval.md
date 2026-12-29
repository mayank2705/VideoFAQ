# Search extensions

[src/videofaq/retrieval.py](../../src/videofaq/retrieval.py)

Retriever supplies complete ranked records. Reranker only assigns pair scores. CrossEncoder loads FastEmbed lazily. Candidate records raw stage scores. Diagnostics describes selected citations and timings. ExplainedResults subclasses list to preserve normal iteration and indexing.

**Example**  explain=True → hits.diagnostics.algorithm

**Imports**  .models, collections.abc, fastembed.rerank.cross_encoder, functools, pydantic, typing. See the [import legend](index.md) for their roles.

**Imported by**  api, search, __init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[Retriever L12](../../src/videofaq/retrieval.py#L12) | `—` | `Protocol` | `—`
[Retriever.search L13](../../src/videofaq/retrieval.py#L13) | `self, query: str, top_k: int, *, video_ids: Sequence[str] \| None` | `Sequence[SearchResult]` | `—`
[Reranker L18](../../src/videofaq/retrieval.py#L18) | `—` | `Protocol` | `—`
[Reranker.score L19](../../src/videofaq/retrieval.py#L19) | `self, query: str, passages: Sequence[str]` | `Sequence[float]` | `—`
[CrossEncoder L22](../../src/videofaq/retrieval.py#L22) | `—` | `—` | `—`
[CrossEncoder.__init__ L23](../../src/videofaq/retrieval.py#L23) | `self, model: str='Xenova/ms-marco-MiniLM-L-6-v2', *, cache_dir: str \| None=None` | `None` | `—`
[CrossEncoder._engine L33](../../src/videofaq/retrieval.py#L33) | `self` | `inferred` | `@cached_property, TextCrossEncoder, RuntimeError`
[CrossEncoder.score L42](../../src/videofaq/retrieval.py#L42) | `self, query: str, passages: Sequence[str]` | `list[float]` | `float, self._engine.rerank, list`
[Candidate L46](../../src/videofaq/retrieval.py#L46) | `chunk_id: str, bm25: float \| None, cosine: float \| None, fusion: float \| None, line_similarity: float \| None, score: float \| None, rerank: float \| None` | `BaseModel` | `—`
[Diagnostics L56](../../src/videofaq/retrieval.py#L56) | `algorithm: str, config: dict, backend: str \| None, model: str \| None, dimensions: int \| None, filters: dict, preprocessing: str, term_count: int, candidates: list[Candidate], selected: list[VideoCitation], latency_ms: float, cache: str, llm_calls: int, tokens: int \| None, cost: float \| None` | `BaseModel` | `—`
[ExplainedResults L74](../../src/videofaq/retrieval.py#L74) | `—` | `list[SearchResult]` | `—`
[ExplainedResults.__init__ L75](../../src/videofaq/retrieval.py#L75) | `self, hits: Sequence[SearchResult], diagnostics: Diagnostics` | `None` | `super().__init__, super`

## Independent check

Run `python -m pytest tests/test_extensions.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Pair scoring grows with candidate count and token length. A scalar-only telemetry sink can reduce diagnostic retention. Never log full hit objects.

**Interview prompt**  Why are RRF and logits kept separately?
