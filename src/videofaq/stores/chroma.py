import json
from collections.abc import Sequence

from ..models import Chunk
from .base import batches


class ChromaStore:
    """Store passages in a Chroma collection, created on first use."""

    def __init__(self, client, collection: str = "videofaq"):
        self.collection = client.get_or_create_collection(
            collection, metadata={"hnsw:space": "cosine"}, embedding_function=None
        )
        self.name = f"chroma:{collection}"

    def upsert(
        self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]
    ) -> None:
        for batch in batches(list(zip(chunks, vectors, strict=True)), 256):
            self.collection.upsert(
                ids=[chunk.chunk_id for chunk, _ in batch],
                embeddings=[list(vector) for _, vector in batch],
                documents=[chunk.text for chunk, _ in batch],
                metadatas=[_metadata(chunk) for chunk, _ in batch],
            )

    def search(
        self, vector: Sequence[float], limit: int, video_ids: Sequence[str] | None
    ) -> list[tuple[Chunk, float]]:
        if video_ids is not None and not video_ids:
            return []
        found = self.collection.query(
            query_embeddings=[list(vector)],
            n_results=limit,
            where=None if video_ids is None else {"video_id": {"$in": list(video_ids)}},
            include=["metadatas", "distances"],
        )
        return [
            (Chunk.model_validate_json(metadata["chunk"]), 1 - distance)
            for metadata, distance in zip(
                found["metadatas"][0], found["distances"][0], strict=True
            )
        ]

    def delete(self, chunk_ids: Sequence[str]) -> None:
        if chunk_ids:
            self.collection.delete(ids=list(chunk_ids))


def _metadata(chunk: Chunk) -> dict:
    # Flat values can be filtered in Chroma. The JSON copy restores the full record.
    flat = {
        "video_id": chunk.video_id,
        "title": chunk.title,
        "source": chunk.source,
        "language": chunk.language,
        "deep_link": chunk.deep_link,
        "start_time": chunk.start_time,
        "end_time": chunk.end_time,
        "keywords": ", ".join(chunk.keywords),
        "speakers": ", ".join(chunk.speakers),
        "chunk": json.dumps(chunk.model_dump(mode="json")),
    }
    return {key: value for key, value in flat.items() if value is not None}
