from collections.abc import Sequence

from ..models import Chunk
from ..storage import _CHUNKS, TranscriptStore, _chunk, _unit


class LocalStore:
    """Exact search over vectors kept in the VideoFAQ database. Needs NumPy."""

    name = "local"

    def __init__(self, store: TranscriptStore):
        self._store = store
        self._db = store.db

    def upsert(
        self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]
    ) -> None:
        with self._store.atomic():
            self._db.executemany(
                """INSERT OR REPLACE INTO vectors (chunk, vector)
                   SELECT id, ? FROM chunks WHERE chunk_id=?""",
                (
                    (_unit(vector).tobytes(), chunk.chunk_id)
                    for chunk, vector in zip(chunks, vectors, strict=True)
                ),
            )

    def search(
        self, vector: Sequence[float], limit: int, video_ids: Sequence[str] | None
    ) -> list[tuple[Chunk, float]]:
        np = _numpy()
        sql = "SELECT chunk, vector FROM vectors"
        if video_ids is not None:
            marks = ",".join("?" * len(video_ids))
            sql += f" JOIN chunks ON id = chunk WHERE video_id IN ({marks})"
        cursor = self._db.execute(sql + " ORDER BY chunk", tuple(video_ids or ()))
        query = np.frombuffer(_unit(vector).tobytes(), dtype="f4")
        best = []
        while rows := cursor.fetchmany(1024):
            if any(len(row["vector"]) != query.nbytes for row in rows):
                raise ValueError("Stored vectors use another model. Call sync() first")
            matrix = np.frombuffer(b"".join(r["vector"] for r in rows), dtype="f4")
            scores = matrix.reshape(len(rows), -1) @ query
            best.extend(
                (float(scores[i]), rows[i]["chunk"])
                for i in np.argsort(-scores, kind="stable")[:limit]
            )
            best = sorted(best, key=lambda pair: (-pair[0], pair[1]))[:limit]
        found = []
        for similarity, key in best:
            row = self._db.execute(f"{_CHUNKS} WHERE chunks.id=?", (key,)).fetchone()
            found.append((_chunk(row), similarity))
        return found

    def delete(self, chunk_ids: Sequence[str]) -> None:
        with self._store.atomic():
            self._db.executemany(
                "DELETE FROM vectors WHERE chunk = (SELECT id FROM chunks WHERE chunk_id=?)",
                ((chunk_id,) for chunk_id in chunk_ids),
            )


def _numpy():
    try:
        import numpy
    except ImportError as exc:
        raise RuntimeError("Install videofaq[embeddings] for vector search") from exc
    return numpy
