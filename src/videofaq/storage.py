"""SQLite persistence for recordings, segments and searchable passages."""

import json
import math
import sqlite3
from array import array
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path

from .models import Chunk, TranscriptSegment, VideoDocument, WordTimestamp

SCHEMA_VERSION = 2

_CHUNKS = """SELECT chunks.*, title, source, source_url, language
             FROM chunks JOIN videos USING(video_id)"""


class TranscriptStore:
    def __init__(self, path: str | Path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        try:
            self._prepare()
        except BaseException:
            self.db.close()
            raise

    @contextmanager
    def atomic(self):
        if self.db.in_transaction:
            yield
        else:
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                yield

    def _prepare(self) -> None:
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise ValueError("Database was created by a newer version of videofaq")
        self.db.execute("PRAGMA foreign_keys = ON")
        if version == SCHEMA_VERSION:
            return
        with self.atomic():
            version = self.db.execute("PRAGMA user_version").fetchone()[0]
            if version == SCHEMA_VERSION:
                return
            if version > SCHEMA_VERSION:
                raise ValueError("Database was created by a newer version of videofaq")
            if version:
                self.db.execute("ALTER TABLE videos ADD COLUMN metadata TEXT")
            self.db.execute("CREATE TABLE collection (version INTEGER NOT NULL)")
            self.db.execute("INSERT INTO collection VALUES (0)")
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS embedding_models(signature TEXT PRIMARY KEY, dimensions INTEGER NOT NULL)"
            )
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS collection_id(id TEXT PRIMARY KEY)"
            )
            self.db.execute(
                "INSERT INTO collection_id VALUES (lower(hex(randomblob(16))))"
            )
            if version == 1:
                self.db.execute("DROP TABLE chunk_index")
                self.db.execute(_FTS)
                self.db.execute("""INSERT INTO chunk_index(rowid,text,keywords)
                    SELECT id,text,(SELECT group_concat(value,' . ') FROM json_each(chunks.keywords)) FROM chunks""")
                self.db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
                return
            for statement in _SCHEMA:
                self.db.execute(statement)
            for table, column in [
                ("videos", "metadata"),
                ("videos", "source_url"),
                ("videos", "content_hash"),
                ("videos", "index_store"),
                ("videos", "index_model"),
                ("segments", "speaker"),
            ]:
                present = self.db.execute(f"PRAGMA table_info({table})")
                if column not in {row["name"] for row in present}:
                    self.db.execute(f"ALTER TABLE {table} ADD COLUMN {column} TEXT")
            self.db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def add(
        self,
        document: VideoDocument,
        segments: Sequence[TranscriptSegment],
        chunks: Sequence[Chunk],
        words: dict[int, tuple[WordTimestamp, ...]] | None = None,
        *,
        metadata: dict | None = None,
        content_hash: str | None = None,
        replace: bool = False,
    ) -> None:
        with self.atomic():
            if replace:
                self._delete(document.video_id)
            cursor = self.db.execute(
                """INSERT INTO videos (video_id,title,source,language,source_url,content_hash)
                   VALUES (:video_id,:title,:source,:language,:source_url,:content_hash)
                   ON CONFLICT(video_id) DO NOTHING""",
                document.model_dump() | {"content_hash": content_hash},
            )
            if not cursor.rowcount:
                raise ValueError(f"Video already exists: {document.video_id}")
            self.db.executemany(
                """INSERT INTO segments (video_id,segment_id,start_time,end_time,text,speaker)
                   VALUES (:video_id,:segment_id,:start_time,:end_time,:text,:speaker)""",
                (segment.model_dump() for segment in segments),
            )
            self.db.executemany(
                """INSERT INTO words (video_id,segment_id,position,word,start_time,end_time)
                   VALUES (?,?,?,?,?,?)""",
                (
                    (
                        document.video_id,
                        segment_id,
                        index,
                        w.word,
                        w.start_time,
                        w.end_time,
                    )
                    for segment_id, timings in (words or {}).items()
                    for index, w in enumerate(timings)
                ),
            )
            self._add_chunks(chunks)
            self.metadata(document.video_id, metadata or {})

    def add_chunks(self, chunks: Sequence[Chunk]) -> None:
        with self.atomic():
            self._add_chunks(chunks)

    def _add_chunks(self, chunks: Sequence[Chunk]) -> None:
        for chunk in chunks:
            cursor = self.db.execute(
                """INSERT INTO chunks (chunk_id,video_id,position,start_time,end_time,
                                       segment_ids,speakers,keywords,text)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (
                    chunk.chunk_id,
                    chunk.video_id,
                    chunk.position,
                    chunk.start_time,
                    chunk.end_time,
                    json.dumps(chunk.segment_ids),
                    json.dumps(chunk.speakers),
                    json.dumps(chunk.keywords),
                    chunk.text,
                ),
            )
            self.db.execute(
                "INSERT INTO chunk_index (rowid,text,keywords) VALUES (?,?,?)",
                (cursor.lastrowid, chunk.text, " . ".join(chunk.keywords)),
            )

    def metadata(self, video_id: str, value: dict | None = None) -> dict:
        if value is not None:
            with self.atomic():
                self.db.execute(
                    "UPDATE videos SET metadata=? WHERE video_id=?",
                    (json.dumps(value), video_id),
                )
                self.bump()
            return value
        row = self._video(video_id)
        return json.loads(row["metadata"] or "{}") if row else {}

    def bump(self):
        self.db.execute("UPDATE collection SET version=version+1")

    def collection_id(self) -> str:
        return self.db.execute("SELECT id FROM collection_id").fetchone()[0]

    def version(self) -> int:
        return self.db.execute("SELECT version FROM collection").fetchone()[0]

    def rebuild(self, video_id: str, chunks: Sequence[Chunk]) -> None:
        with self.atomic():
            self._clear_chunks(video_id)
            self._add_chunks(chunks)
            self.set_indexed(video_id, None, None)
            self.bump()

    def delete(self, video_id: str) -> None:
        with self.atomic():
            self._delete(video_id)

    def _delete(self, video_id: str) -> None:
        self._clear_chunks(video_id)
        for table in ["words", "segments", "videos"]:
            self.db.execute(f"DELETE FROM {table} WHERE video_id=?", (video_id,))
        self.bump()

    def _clear_chunks(self, video_id: str) -> None:
        key = (video_id,)
        for table, column in [("chunk_index", "rowid"), ("vectors", "chunk")]:
            self.db.execute(
                f"""DELETE FROM {table} WHERE {column} IN
                    (SELECT id FROM chunks WHERE video_id=?)""",
                key,
            )
        for table in ["segment_vectors", "chunks"]:
            self.db.execute(f"DELETE FROM {table} WHERE video_id=?", key)

    def get_words(self, video_id: str, segment_id: int) -> list[WordTimestamp]:
        rows = self.db.execute(
            """SELECT word,start_time,end_time FROM words
               WHERE video_id=? AND segment_id=? ORDER BY position""",
            (video_id, segment_id),
        )
        return [WordTimestamp(**row) for row in rows]

    def get_video(self, video_id: str) -> VideoDocument | None:
        row = self._video(video_id)
        return VideoDocument(**row) if row else None

    def videos(self, ids: Sequence[str] | None = None) -> list[VideoDocument]:
        rows = (
            self.db.execute("SELECT * FROM videos ORDER BY video_id")
            if ids is None
            else self.db.execute(
                "SELECT * FROM videos WHERE video_id IN (SELECT value FROM json_each(?)) ORDER BY video_id",
                (json.dumps(list(ids)),),
            )
        )
        return [VideoDocument(**row) for row in rows]

    def content_hash(self, video_id: str) -> str | None:
        row = self._video(video_id)
        return row["content_hash"] if row else None

    def indexed_in(self, video_id: str) -> tuple[str | None, str | None]:
        """Return the vector store and embedding model that hold this video."""
        row = self._video(video_id)
        return (row["index_store"], row["index_model"]) if row else (None, None)

    def set_indexed(self, video_id: str, store: str | None, model: str | None) -> None:
        with self.atomic():
            self.db.execute(
                "UPDATE videos SET index_store=?, index_model=? WHERE video_id=?",
                (store, model, video_id),
            )

    def has_other_model(self, store: str, model: str) -> bool:
        return bool(
            self.db.execute(
                """SELECT EXISTS (SELECT 1 FROM videos
                   WHERE index_store IS NOT NULL AND (index_store<>? OR index_model IS NULL OR index_model<>?))""",
                (store, model),
            ).fetchone()[0]
        )

    def unchunked(self) -> list[str]:
        rows = self.db.execute(
            """SELECT video_id FROM videos v
               WHERE EXISTS (SELECT 1 FROM segments WHERE video_id=v.video_id)
                 AND NOT EXISTS (SELECT 1 FROM chunks WHERE video_id=v.video_id)"""
        )
        return [row[0] for row in rows.fetchall()]

    def _video(self, video_id: str) -> sqlite3.Row | None:
        return self.db.execute(
            "SELECT * FROM videos WHERE video_id=?", (video_id,)
        ).fetchone()

    def segments(
        self, video_id: str, segment_ids: Sequence[int] | None = None
    ) -> list[TranscriptSegment]:
        rows = self.db.execute(
            """SELECT segments.*, language FROM segments JOIN videos USING(video_id)
               WHERE video_id=? """
            + (
                ""
                if segment_ids is None
                else "AND segment_id IN (SELECT value FROM json_each(?))"
            )
            + " ORDER BY start_time, segment_id",
            (video_id,) if segment_ids is None else (video_id, json.dumps(segment_ids)),
        )
        return [TranscriptSegment(**row) for row in rows]

    def chunks(self, video_id: str) -> list[Chunk]:
        rows = self.db.execute(
            f"{_CHUNKS} WHERE video_id=? ORDER BY position", (video_id,)
        )
        return [_chunk(row) for row in rows]

    def match(
        self, expression: str, limit: int, video_ids: Sequence[str] | None
    ) -> Iterator[tuple[Chunk, float]]:
        """Yield the passages that best match an FTS5 expression."""
        rows = self.db.execute(
            """SELECT chunks.*, title, source, source_url, language, bm25(chunk_index,1.0,0.5) AS relevance
                FROM chunks JOIN videos USING(video_id) JOIN chunk_index ON chunk_index.rowid = chunks.id
                WHERE chunk_index MATCH ? AND (? IS NULL OR
                      video_id IN (SELECT value FROM json_each(?)))
                ORDER BY bm25(chunk_index, 1.0, 0.5), video_id, position LIMIT ?""",
            (
                expression,
                *[None if video_ids is None else json.dumps(list(video_ids))] * 2,
                limit,
            ),
        )
        for row in rows:
            yield _chunk(row), row["relevance"]

    def coverage(
        self, terms: Sequence[str], chunk_ids: Sequence[str]
    ) -> dict[str, float]:
        """Return the share of the terms that each passage contains."""
        found: dict[str, float] = {}
        for term in terms:
            rows = self.db.execute(
                """SELECT chunk_id FROM chunk_index
                   JOIN chunks ON chunks.id = chunk_index.rowid
                   WHERE chunk_index MATCH ? AND chunk_index.rowid IN (
                       SELECT id FROM chunks
                       WHERE chunk_id IN (SELECT value FROM json_each(?)))""",
                (f'"{term}"', json.dumps(list(chunk_ids))),
            )
            for (chunk_id,) in rows:
                found[chunk_id] = found.get(chunk_id, 0) + 1 / len(terms)
        return found

    def set_segment_vectors(
        self,
        video_id: str,
        segment_ids: Sequence[int],
        vectors: Sequence[Sequence[float]],
        *,
        reset: bool = True,
    ) -> None:
        with self.atomic():
            if reset:
                self.db.execute(
                    "DELETE FROM segment_vectors WHERE video_id=?", (video_id,)
                )
            self.db.executemany(
                "INSERT INTO segment_vectors VALUES (?,?,?)",
                (
                    (video_id, segment_id, _unit(vector).tobytes())
                    for segment_id, vector in zip(segment_ids, vectors, strict=True)
                ),
            )

    def closest(
        self, chunk: Chunk, target: Sequence[float]
    ) -> tuple[int | None, float]:
        """Find the segment of a passage closest to a vector, and its similarity."""
        rows = self.db.execute(
            """SELECT segment_id, vector FROM segment_vectors
               WHERE video_id=? AND segment_id IN (SELECT value FROM json_each(?))""",
            (chunk.video_id, json.dumps(chunk.segment_ids)),
        )
        query = _unit(target)
        best, most = None, -2.0
        for segment_id, blob in rows:
            vector = array("f", blob)
            score = sum(a * b for a, b in zip(query, vector, strict=True))
            if score > most:
                best, most = segment_id, score
        return best, most

    def highlight(self, expression: str, chunk_id: str, mark: str) -> str | None:
        """Return the passage with `mark` before each matching word."""
        row = self.db.execute(
            """SELECT highlight(chunk_index, 0, ?, '') FROM chunk_index
               WHERE chunk_index MATCH ? AND
                     rowid = (SELECT id FROM chunks WHERE chunk_id=?)""",
            (mark, "{text} : (" + expression + ")", chunk_id),
        ).fetchone()
        return row[0] if row else None

    def close(self) -> None:
        self.db.close()


def _unit(vector: Sequence[float]) -> array:
    """Scale a vector to length one, so that dot products are cosine similarities."""
    norm = math.hypot(*vector)
    if not math.isfinite(norm):
        raise ValueError("Embedding must be finite")
    if not norm:
        raise ValueError("Embedding must not be all zeros")
    return array("f", (value / norm for value in vector))


def _chunk(row: sqlite3.Row) -> Chunk:
    values = {k: row[k] for k in row.keys() if k in Chunk.model_fields}
    for name in ["segment_ids", "speakers", "keywords"]:
        values[name] = json.loads(values[name])
    return Chunk(**values)


_FTS = """CREATE VIRTUAL TABLE chunk_index USING fts5(
        text, keywords, tokenize = "porter unicode61 categories 'L* N* Co M*'"
    )"""

_SCHEMA = [
    """CREATE TABLE IF NOT EXISTS videos (
        video_id TEXT PRIMARY KEY, title TEXT NOT NULL,
        source TEXT NOT NULL, language TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS segments (
        video_id TEXT REFERENCES videos(video_id) NOT NULL,
        segment_id INTEGER NOT NULL, start_time REAL NOT NULL,
        end_time REAL NOT NULL, text TEXT NOT NULL,
        PRIMARY KEY (video_id, segment_id)
    )""",
    """CREATE TABLE IF NOT EXISTS words (
        video_id TEXT NOT NULL, segment_id INTEGER NOT NULL,
        position INTEGER NOT NULL, word TEXT NOT NULL,
        start_time REAL NOT NULL, end_time REAL NOT NULL,
        PRIMARY KEY (video_id, segment_id, position),
        FOREIGN KEY (video_id, segment_id) REFERENCES segments(video_id, segment_id)
    )""",
    """CREATE TABLE chunks (
        id INTEGER PRIMARY KEY, chunk_id TEXT NOT NULL UNIQUE,
        video_id TEXT NOT NULL REFERENCES videos(video_id),
        position INTEGER NOT NULL, start_time REAL NOT NULL, end_time REAL NOT NULL,
        segment_ids TEXT NOT NULL, speakers TEXT NOT NULL, keywords TEXT NOT NULL,
        text TEXT NOT NULL, UNIQUE (video_id, position)
    )""",
    _FTS,
    """CREATE TABLE vectors (
        chunk INTEGER PRIMARY KEY REFERENCES chunks(id), vector BLOB NOT NULL
    )""",
    """CREATE TABLE segment_vectors (
        video_id TEXT NOT NULL, segment_id INTEGER NOT NULL, vector BLOB NOT NULL,
        PRIMARY KEY (video_id, segment_id),
        FOREIGN KEY (video_id, segment_id) REFERENCES segments(video_id, segment_id)
    )""",
]
