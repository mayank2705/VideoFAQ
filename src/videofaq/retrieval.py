"""Public retrieval extension points and text-free diagnostics."""

from collections.abc import Sequence
from functools import cached_property
from typing import Protocol

from pydantic import BaseModel, Field

from .models import SearchResult, VideoCitation


class Retriever(Protocol):
    def search(
        self, query: str, top_k: int, *, video_ids: Sequence[str] | None
    ) -> Sequence[SearchResult]: ...


class Reranker(Protocol):
    def score(self, query: str, passages: Sequence[str]) -> Sequence[float]: ...


class CrossEncoder:
    def __init__(
        self,
        model: str = "Xenova/ms-marco-MiniLM-L-6-v2",
        *,
        cache_dir: str | None = None,
    ):
        self.cache_dir = cache_dir
        self.model = model

    @cached_property
    def _engine(self):
        try:
            from fastembed.rerank.cross_encoder import TextCrossEncoder
        except ImportError as exc:
            raise RuntimeError(
                "Install videofaq[embeddings] for cross-encoder reranking"
            ) from exc
        return TextCrossEncoder(model_name=self.model, cache_dir=self.cache_dir)

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        return [float(s) for s in self._engine.rerank(query, list(passages))]


class Candidate(BaseModel):
    chunk_id: str
    bm25: float | None = None
    cosine: float | None = None
    fusion: float | None = None
    line_similarity: float | None = None
    score: float | None = None
    rerank: float | None = None


class Diagnostics(BaseModel):
    algorithm: str
    config: dict
    backend: str | None = None
    model: str | None = None
    dimensions: int | None = None
    filters: dict
    preprocessing: str
    term_count: int
    candidates: list[Candidate] = Field(default_factory=list)
    selected: list[VideoCitation] = Field(default_factory=list)
    latency_ms: float = 0
    cache: str = "disabled"
    llm_calls: int = 0
    tokens: int | None = None
    cost: float | None = None


class ExplainedResults(list[SearchResult]):
    def __init__(self, hits: Sequence[SearchResult], diagnostics: Diagnostics):
        super().__init__(hits)
        self.diagnostics = diagnostics
