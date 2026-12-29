# Ranking and localization

[src/videofaq/search.py](../../src/videofaq/search.py)

search forms quoted FTS terms, weights rank lists and shortlists by RRF. closest and coverage decide final scores. _spoken counts highlighted words per cue. _results removes duplicate moments before the top-k cutoff and falls back to passage timing for remote-only content. _keyword streams all segments through a heap for the earlier intersection baseline.

**Example**  payment gateway failure → launch ahead of training

**Imports**  .config, .embeddings, .models, .retrieval, .storage, .stores, .text, collections, collections.abc, heapq, json. See the [import legend](index.md) for their roles.

**Imported by**  api.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[search L21](../../src/videofaq/search.py#L21) | `store: TranscriptStore, query: str, top_k: int, *, embedder: Embedder \| None=None, vectors: VectorStore \| None=None, video_ids: Sequence[str] \| None=None, min_similarity: float=0, settings: QuerySettings \| None=None, trace: dict[str, Candidate] \| None=None, target: Sequence[float] \| None=None, expected_key: str \| None=None` | `list[SearchResult]` | `list, ' OR '.join, defaultdict, enumerate, ranked.sort, _results, QuerySettings, ValueError, _keyword, dict.fromkeys`
[_results L107](../../src/videofaq/search.py#L107) | `store: TranscriptStore, ranked: Iterable[tuple[Chunk, int \| None, float, float \| None]], top_k: int` | `list[SearchResult]` | `set, seen.add, results.append, SearchResult, len, store.segments`
[_spoken L140](../../src/videofaq/search.py#L140) | `store: TranscriptStore, expression: str, chunk: Chunk` | `int \| None` | `store.highlight, store.segments, chr, len, marked[start:position].split, ord, words`
[_keyword L162](../../src/videofaq/search.py#L162) | `store: TranscriptStore, query: str, k: int, ids: Sequence[str] \| None` | `list[SearchResult]` | `set, store.db.execute, heapq.nsmallest, words, next, hits.append, store.segments, SearchResult, json.dumps, len`

## Independent check

Run `python -m pytest tests/test_search.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

FTS depends on postings, baseline scans all cues, dense exact search scans eligible vectors. A pairwise reranker cannot recover a candidate lost earlier.

**Interview prompt**  How does a narrow shortlist affect recall?
