import json
from collections.abc import Sequence

from ..models import Chunk


class PgVectorStore:
    """Store passages in a PostgreSQL table using the pgvector extension.

    Pass an open psycopg connection. The table is created on first use, and each
    write is committed in its own transaction. Search is exact. For very large
    collections you can add an HNSW index with vector_cosine_ops, which makes searches
    over all videos approximate.
    """

    def __init__(self, connection, table: str = "videofaq_chunks"):
        from psycopg import sql

        self.connection = connection
        self.table = sql.Identifier(table)
        self.name = f"pgvector:{table}"

    def _run(self, statement: str, values=None, *, many: bool = False, **parts):
        from psycopg import sql

        query = sql.SQL(statement).format(table=self.table, **parts)
        cursor = self.connection.cursor()
        if many:
            cursor.executemany(query, values)
        else:
            cursor.execute(query, values)
        return cursor

    def _exists(self) -> bool:
        name = self.table.as_string(self.connection)
        return self._run("SELECT to_regclass(%s)", (name,)).fetchone()[0] is not None

    def upsert(
        self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]
    ) -> None:
        from psycopg import sql

        rows = [
            (
                chunk.chunk_id,
                chunk.video_id,
                chunk.start_time,
                chunk.end_time,
                list(chunk.keywords),
                chunk.text,
                json.dumps(
                    chunk.model_dump(mode="json") | {"deep_link": chunk.deep_link}
                ),
                _literal(vector),
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        if not rows:
            return
        with self.connection.transaction():
            if not self._exists():
                self._run("CREATE EXTENSION IF NOT EXISTS vector")
                self._run(
                    """CREATE TABLE {table} (
                        chunk_id text PRIMARY KEY, video_id text NOT NULL,
                        start_time double precision NOT NULL,
                        end_time double precision NOT NULL,
                        keywords text[] NOT NULL, content text NOT NULL,
                        metadata jsonb NOT NULL, embedding vector({size}) NOT NULL
                    )""",
                    size=sql.Literal(len(vectors[0])),
                )
                self._run("CREATE INDEX ON {table} (video_id)")
            self._run(
                """INSERT INTO {table} VALUES (%s,%s,%s,%s,%s,%s,%s,%s::vector)
                   ON CONFLICT (chunk_id) DO UPDATE SET
                     video_id=EXCLUDED.video_id, start_time=EXCLUDED.start_time,
                     end_time=EXCLUDED.end_time, keywords=EXCLUDED.keywords,
                     content=EXCLUDED.content, metadata=EXCLUDED.metadata,
                     embedding=EXCLUDED.embedding""",
                rows,
                many=True,
            )

    def search(
        self, vector: Sequence[float], limit: int, video_ids: Sequence[str] | None
    ) -> list[tuple[Chunk, float]]:
        with self.connection.transaction():
            if not self._exists():
                return []
            rows = self._run(
                # An HNSW index filters too late and can miss results. Adding zero
                # keeps filtered searches exact even if one exists.
                """SELECT metadata, 1 - (embedding <=> %(vector)s::vector) FROM {table}
                   """
                + (
                    "ORDER BY embedding <=> %(vector)s::vector"
                    if video_ids is None
                    else "WHERE video_id = ANY(%(ids)s::text[]) "
                    "ORDER BY (embedding <=> %(vector)s::vector) + 0"
                )
                + " LIMIT %(limit)s",
                {
                    "vector": _literal(vector),
                    "ids": None if video_ids is None else list(video_ids),
                    "limit": limit,
                },
            ).fetchall()
        return [(Chunk.model_validate(data), float(score)) for data, score in rows]

    def delete(self, chunk_ids: Sequence[str]) -> None:
        with self.connection.transaction():
            if chunk_ids and self._exists():
                self._run(
                    "DELETE FROM {table} WHERE chunk_id = ANY(%s)", (list(chunk_ids),)
                )


def _literal(vector: Sequence[float]) -> str:
    return "[" + ",".join(map(repr, map(float, vector))) + "]"
