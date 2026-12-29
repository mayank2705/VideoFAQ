"""Hybrid retrieval: English keyword search, optionally combined with vector search."""

import heapq
import json
from collections import defaultdict
from collections.abc import Iterable, Sequence

from .config import QuerySettings
from .embeddings import Embedder
from .models import Chunk, SearchResult
from .retrieval import Candidate
from .storage import TranscriptStore
from .stores import VectorStore
from .text import content_words, words

WORD_BONUS = 0.05  # Lifts passages that contain the words of the query.
_MARK = "\x02"
_RANK_OFFSET = 60  # The usual constant for reciprocal rank fusion.


def search(
    store: TranscriptStore,
    query: str,
    top_k: int,
    *,
    embedder: Embedder | None = None,
    vectors: VectorStore | None = None,
    video_ids: Sequence[str] | None = None,
    min_similarity: float = 0,
    settings: QuerySettings | None = None,
    trace: dict[str, Candidate] | None = None,
    target: Sequence[float] | None = None,
    expected_key: str | None = None,
) -> list[SearchResult]:
    settings = settings or QuerySettings()
    if top_k < 1:
        raise ValueError("top_k must be positive")
    if settings.mode == "keyword":
        return _keyword(store, query, top_k, video_ids)
    terms = list(dict.fromkeys(content_words(query)))
    if not terms:
        return []
    expression = " OR ".join(f'"{term}"' for term in terms)
    limit = settings.candidates or max(20, top_k * 4)
    chunks: dict[str, Chunk] = {}
    scores: defaultdict[str, float] = defaultdict(float)
    if settings.mode != "semantic":
        for rank, (chunk, bm25) in enumerate(
            store.match(expression, limit, video_ids), 1
        ):
            key = chunk.chunk_id
            chunks[key] = chunk
            scores[key] += settings.lexical_weight / (_RANK_OFFSET + rank)
            if trace is not None:
                trace[key] = Candidate(chunk_id=key, bm25=bm25, fusion=scores[key])
    if embedder is None or vectors is None:
        spoken = (
            (chunk, _spoken(store, expression, chunk), scores[chunk_id], None)
            for chunk_id, chunk in chunks.items()
        )
        return _results(store, spoken, top_k)

    if target is None:
        target = embedder.embed_query(query)
    similarities = {}
    for rank, (chunk, similarity) in enumerate(
        vectors.search(target, limit, video_ids), 1
    ):
        if video_ids is not None and chunk.video_id not in video_ids:
            continue
        if expected_key is not None and chunk.embedding_key != expected_key:
            raise ValueError(
                "External collection contains another model or legacy vectors. Use an isolated collection and sync()"
            )
        chunks.setdefault(chunk.chunk_id, chunk)
        scores[chunk.chunk_id] += settings.dense_weight / (_RANK_OFFSET + rank)
        if trace is not None:
            item = trace.setdefault(chunk.chunk_id, Candidate(chunk_id=chunk.chunk_id))
            item.cosine = similarity
            item.fusion = scores[chunk.chunk_id]
        similarities[chunk.chunk_id] = similarity
    # Fusion picks the candidates. Their closest lines decide the order.
    candidates = sorted(scores, key=lambda i: (-scores[i], i))[
        : max(settings.rerank_limit, top_k * 2)
    ]
    coverage = {} if settings.mode == "semantic" else store.coverage(terms, candidates)
    ranked = []
    for chunk_id in candidates:
        chunk = chunks[chunk_id]
        segment_id, similarity = store.closest(chunk, target)
        if segment_id is None:  # Not embedded yet, or known only to a shared store.
            segment_id = (
                None
                if settings.mode == "semantic"
                else _spoken(store, expression, chunk)
            )
            similarity = similarities.get(chunk_id, 0)
        if trace is not None:
            trace[chunk_id].line_similarity = similarity
        if similarity >= min_similarity:
            score = max(1e-12, 1 + similarity + WORD_BONUS * coverage.get(chunk_id, 0))
            ranked.append((chunk, segment_id, score, similarity))
    ranked.sort(key=lambda r: (-r[2], r[0].video_id, r[0].position))
    return _results(store, ranked, top_k)


def _results(
    store: TranscriptStore,
    ranked: Iterable[tuple[Chunk, int | None, float, float | None]],
    top_k: int,
) -> list[SearchResult]:
    """Turn ranked passages and their best segments into results."""
    results: list[SearchResult] = []
    seen = set()
    for chunk, segment_id, score, similarity in ranked:
        # Overlapping passages can lead to the same moment. Keep the better one.
        key = (chunk.video_id, segment_id or chunk.chunk_id)
        if key in seen:
            continue
        seen.add(key)
        if segment_id is None:
            moment = {
                "video_id": chunk.video_id,
                "segment_id": chunk.segment_ids[0],
                "start_time": chunk.start_time,
                "end_time": chunk.end_time,
                "text": chunk.text,
                "language": chunk.language,
            }
        else:
            moment = store.segments(chunk.video_id, [segment_id])[0].model_dump()
        results.append(
            SearchResult(**moment, score=score, similarity=similarity, chunk=chunk)
        )
        if len(results) == top_k:
            break
    return results


def _spoken(store: TranscriptStore, expression: str, chunk: Chunk) -> int | None:
    """Find the segment that contains the most distinct matching words."""
    mark = _MARK
    while mark in chunk.text:
        mark = chr(ord(mark) + 1)
    marked = store.highlight(expression, chunk.chunk_id, mark)
    if marked is None:
        return None
    best, most, position = None, 0, 0
    for segment in store.segments(chunk.video_id, chunk.segment_ids):
        start, plain = position, 0
        while position < len(marked) and plain < len(segment.text):
            plain += marked[position] != mark
            position += 1
        hits = marked[start:position].split(mark)[1:]
        position += 1  # The space that joins segments.
        count = len({w[0] for hit in hits if (w := words(hit))})
        if count > most:
            best, most = segment.segment_id, count
    return best


def _keyword(
    store: TranscriptStore, query: str, k: int, ids: Sequence[str] | None
) -> list[SearchResult]:
    """HEAD's segment-level Unicode token intersection, with passage context."""
    terms = set(words(query))
    if not terms:
        return []
    rows = store.db.execute(
        """SELECT video_id,segment_id,text FROM segments
        WHERE ? IS NULL OR video_id IN (SELECT value FROM json_each(?))""",
        (None, None) if ids is None else (1, json.dumps(list(ids))),
    )
    matches = (
        (-score, v, i)
        for v, i, t in rows
        if (score := len(terms.intersection(words(t))))
    )
    hits = []
    for neg, v, i in heapq.nsmallest(k, matches):
        chunk = next(c for c in store.chunks(v) if i in c.segment_ids)
        line = store.segments(v, [i])[0]
        hits.append(SearchResult(**line.model_dump(), score=-neg, chunk=chunk))
    return hits
