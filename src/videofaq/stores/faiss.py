"""FAISS FlatIP acceleration with durable SQLite source vectors."""

import json
from collections.abc import Sequence

from ..models import Chunk
from ..storage import _CHUNKS, _chunk, _unit
from .local import LocalStore, _numpy


class FaissStore(LocalStore):
    """Cache one exact index per connection. Filters are applied before indexing."""

    _key = None

    def search(
        self, vector: Sequence[float], limit: int, video_ids: Sequence[str] | None
    ) -> list[tuple[Chunk, float]]:
        if video_ids is not None and not video_ids:
            return []
        try:
            import faiss
        except ImportError as exc:
            raise RuntimeError("Install videofaq[faiss] for FAISS search") from exc
        np = _numpy()
        size = len(vector)
        ids = None if video_ids is None else json.dumps(list(video_ids))
        key = (
            self._db.total_changes,
            self._db.execute("PRAGMA data_version").fetchone()[0],
            ids,
            size,
        )
        if key != self._key:
            index = faiss.IndexFlatIP(size)
            keys = []
            cursor = self._db.execute(
                """SELECT chunk,vector FROM vectors JOIN chunks ON chunks.id=chunk
                WHERE ? IS NULL OR video_id IN (SELECT value FROM json_each(?)) ORDER BY chunk""",
                (ids, ids),
            )
            while batch := cursor.fetchmany(1024):
                if any(len(blob) != size * 4 for _, blob in batch):
                    raise ValueError("FAISS dimension mismatch. Call sync()")
                index.add(
                    np.frombuffer(b"".join(v for _, v in batch), dtype="f4").reshape(
                        -1, size
                    )
                )
                keys.extend(i for i, _ in batch)
            self._key, self._keys, self._index = key, keys, index
        if not self._keys:
            return []
        scores, indices = self._index.search(
            np.asarray([_unit(vector)], dtype="f4"), min(limit, len(self._keys))
        )
        return [
            (
                _chunk(
                    self._db.execute(
                        f"{_CHUNKS} WHERE chunks.id=?", (self._keys[i],)
                    ).fetchone()
                ),
                float(score),
            )
            for i, score in zip(indices[0], scores[0], strict=True)
        ]
