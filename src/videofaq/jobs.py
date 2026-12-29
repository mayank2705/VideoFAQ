"""Single-host durable queue for trusted local files. Run workers separately."""

import sqlite3
from pathlib import Path
from time import time
from uuid import uuid4

from .api import VideoFAQ, _file_hash


class IngestionQueue:
    def __init__(self, path: str | Path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS jobs(
            id INTEGER PRIMARY KEY, path TEXT, video_id TEXT, digest TEXT,
            state TEXT DEFAULT 'pending', lease REAL DEFAULT 0, owner TEXT,
            attempts INTEGER DEFAULT 0, error TEXT, UNIQUE(video_id,digest))""")

    def enqueue(self, path: Path, video_id: str) -> int:
        if not path.is_file() or not video_id.strip():
            raise ValueError("Supply a file and nonblank video_id")
        digest = _file_hash(path)
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO jobs(path,video_id,digest) VALUES(?,?,?)",
                (str(path.resolve()), video_id.strip(), digest),
            )
            return self.db.execute(
                "SELECT id FROM jobs WHERE video_id=? AND digest=?",
                (video_id.strip(), digest),
            ).fetchone()[0]

    def status(self, job: int) -> dict:
        row = self.db.execute(
            "SELECT state,attempts,error FROM jobs WHERE id=?", (job,)
        ).fetchone()
        if row is None:
            raise KeyError(job)
        return dict(row)

    def run_one(
        self, app: VideoFAQ, *, lease_seconds: float = 3600, attempts: int = 3
    ) -> bool:
        """Claim one job atomically. A crashed worker's lease expires."""
        if lease_seconds <= 0 or attempts <= 0:
            raise ValueError("Use positive lease_seconds and attempts")
        owner = uuid4().hex
        with self.db:
            self.db.execute(
                "UPDATE jobs SET state='failed' WHERE state='running' AND lease<? AND attempts>=?",
                (time(), attempts),
            )
            row = self.db.execute(
                """UPDATE jobs SET owner=?,lease=?,state='running',attempts=attempts+1
                WHERE id=(SELECT id FROM jobs WHERE state='pending' OR (state='running' AND lease<?) ORDER BY id LIMIT 1)
                RETURNING *""",
                (owner, time() + lease_seconds, time()),
            ).fetchone()
        if row is None:
            return False
        state, error = "done", None
        try:
            path, key = Path(row["path"]), row["video_id"]
            if _file_hash(path) != row["digest"]:
                raise ValueError("Source changed")
            if app._store.content_hash(key) == row["digest"]:
                app._index(key)
            elif path.suffix.lower() in {".srt", ".vtt"}:
                app.ingest_transcript(path, key)
            else:
                app.ingest_media(path, video_id=key)
        except Exception as exc:
            state = "failed" if row["attempts"] >= attempts else "pending"
            error = type(exc).__name__
        with self.db:
            self.db.execute(
                "UPDATE jobs SET state=?,error=? WHERE owner=?", (state, error, owner)
            )
        return True

    def close(self) -> None:
        self.db.close()
