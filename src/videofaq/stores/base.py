from collections.abc import Iterator, Sequence
from typing import Protocol

from ..models import Chunk


class VectorStore(Protocol):
    name: str
    """Identifies the destination, so a database knows where its videos are indexed."""

    def upsert(
        self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]
    ) -> None:
        """Write passages, replacing any that have the same chunk_id."""

    def search(
        self, vector: Sequence[float], limit: int, video_ids: Sequence[str] | None
    ) -> list[tuple[Chunk, float]]:
        """Return the nearest passages with their cosine similarity, best first."""

    def delete(self, chunk_ids: Sequence[str]) -> None:
        """Remove passages. Unknown IDs are ignored."""


def batches(items: Sequence, size: int) -> Iterator[Sequence]:
    for start in range(0, len(items), size):
        yield items[start : start + size]
