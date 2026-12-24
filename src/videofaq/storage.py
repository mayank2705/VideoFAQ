"""SQLite persistence for recordings and their ordered segments."""

import sqlite3
from collections.abc import Iterator
from pathlib import Path

from .models import TranscriptSegment, VideoDocument, WordTimestamp


class TranscriptStore:
    def __init__(self, path: str | Path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE IF NOT EXISTS videos (
                video_id TEXT PRIMARY KEY, title TEXT NOT NULL,
                source TEXT NOT NULL, language TEXT
            );
            CREATE TABLE IF NOT EXISTS segments (
                video_id TEXT REFERENCES videos(video_id) NOT NULL,
                segment_id INTEGER NOT NULL, start_time REAL NOT NULL,
                end_time REAL NOT NULL, text TEXT NOT NULL,
                PRIMARY KEY (video_id, segment_id)
            );
            CREATE TABLE IF NOT EXISTS words (
                video_id TEXT NOT NULL, segment_id INTEGER NOT NULL,
                position INTEGER NOT NULL, word TEXT NOT NULL,
                start_time REAL NOT NULL, end_time REAL NOT NULL,
                PRIMARY KEY (video_id, segment_id, position),
                FOREIGN KEY (video_id, segment_id) REFERENCES segments(video_id, segment_id)
            );
        """)

    def add(
        self,
        document: VideoDocument,
        segments: list[TranscriptSegment],
        words: dict[int, tuple[WordTimestamp, ...]] | None = None,
    ) -> None:
        with self.db:
            cursor = self.db.execute(
                """INSERT INTO videos (video_id,title,source,language)
                   VALUES (:video_id,:title,:source,:language)
                   ON CONFLICT(video_id) DO NOTHING""",
                document.model_dump(),
            )
            if not cursor.rowcount:
                raise ValueError(f"Video already exists: {document.video_id}")
            self.db.executemany(
                """INSERT INTO segments (video_id,segment_id,start_time,end_time,text)
                   VALUES (:video_id,:segment_id,:start_time,:end_time,:text)""",
                (segment.model_dump() for segment in segments),
            )
            if words:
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
                        for segment_id, timings in words.items()
                        for index, w in enumerate(timings)
                    ),
                )

    def get_words(self, video_id: str, segment_id: int) -> list[WordTimestamp]:
        rows = self.db.execute(
            """SELECT word,start_time,end_time FROM words
               WHERE video_id=? AND segment_id=? ORDER BY position""",
            (video_id, segment_id),
        )
        return [WordTimestamp(**row) for row in rows]

    def get_video(self, video_id: str) -> VideoDocument | None:
        row = self.db.execute(
            "SELECT * FROM videos WHERE video_id=?", (video_id,)
        ).fetchone()
        return VideoDocument(**row) if row else None

    def segments(self) -> Iterator[sqlite3.Row]:
        yield from self.db.execute(
            "SELECT segments.*, language FROM segments JOIN videos USING(video_id)"
        )

    def close(self) -> None:
        self.db.close()
