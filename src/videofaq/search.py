"""Whole-word retrieval with a bounded top-k heap."""

import heapq
import unicodedata

from .models import SearchResult
from .storage import TranscriptStore


def _terms(text: str) -> set[str]:
    # Keep combining marks with their letters, including Hindi vowel signs.
    normalized = unicodedata.normalize("NFC", text.casefold())
    words = "".join(
        c if c.isalnum() or unicodedata.category(c).startswith("M") else " "
        for c in normalized
    )
    return set(words.split())


def search(store: TranscriptStore, query: str, top_k: int) -> list[SearchResult]:
    if top_k < 1:
        raise ValueError("top_k must be positive")
    terms = _terms(query)
    if not terms:
        return []

    def matches():
        for row in store.segments():
            score = len(terms & _terms(row["text"]))
            if score:
                yield SearchResult(**row, score=score)

    return heapq.nsmallest(
        top_k, matches(), key=lambda r: (-r.score, r.video_id, r.segment_id)
    )
