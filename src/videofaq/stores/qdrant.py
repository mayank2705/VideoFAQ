from collections.abc import Sequence
from uuid import UUID

from ..models import Chunk
from .base import batches


class QdrantStore:
    """Store passages in a Qdrant collection, created on first use."""

    def __init__(self, client, collection: str = "videofaq"):
        self.client = client
        self.collection = collection
        self.name = f"qdrant:{collection}"

    def upsert(
        self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]
    ) -> None:
        from qdrant_client import models

        points = [
            models.PointStruct(
                id=str(UUID(chunk.chunk_id)),
                vector=list(vector),
                payload=chunk.model_dump(mode="json") | {"deep_link": chunk.deep_link},
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        if not points:
            return
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(
                self.collection,
                vectors_config=models.VectorParams(
                    size=len(points[0].vector), distance=models.Distance.COSINE
                ),
            )
            self.client.create_payload_index(
                self.collection, "video_id", models.PayloadSchemaType.KEYWORD
            )
        for batch in batches(points, 256):
            self.client.upsert(self.collection, list(batch), wait=True)

    def search(
        self, vector: Sequence[float], limit: int, video_ids: Sequence[str] | None
    ) -> list[tuple[Chunk, float]]:
        from qdrant_client import models

        if not self.client.collection_exists(self.collection):
            return []
        only = None
        if video_ids is not None:
            match = models.MatchAny(any=list(video_ids))
            only = models.Filter(
                must=[models.FieldCondition(key="video_id", match=match)]
            )
        found = self.client.query_points(
            self.collection,
            query=list(vector),
            query_filter=only,
            limit=limit,
            with_payload=True,
        )
        return [(Chunk.model_validate(p.payload), p.score) for p in found.points]

    def delete(self, chunk_ids: Sequence[str]) -> None:
        if chunk_ids and self.client.collection_exists(self.collection):
            self.client.delete(
                self.collection, [str(UUID(i)) for i in chunk_ids], wait=True
            )
