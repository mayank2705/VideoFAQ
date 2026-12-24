from pathlib import Path
from types import TracebackType
from typing import Self

from .models import SearchResult, VideoDocument
from .search import search
from .storage import TranscriptStore
from .subtitles import parse_transcript


class VideoFAQ:
    """A local transcript collection. Use as a context manager or call close()."""

    def __init__(self, database_path: str | Path = "video.db"):
        self._store = TranscriptStore(database_path)

    def ingest_transcript(
        self,
        path: str | Path,
        video_id: str,
        *,
        title: str | None = None,
        language: str | None = None,
    ) -> VideoDocument:
        """Import a complete transcript under a new, unique video ID."""
        path = Path(path)
        document = VideoDocument(
            video_id=video_id,
            source=path.name,
            title=title or path.stem,
            language=language,
        )
        segments = parse_transcript(path, document.video_id, document.language)
        self._store.add(document, segments)
        return document

    def get_video(self, video_id: str) -> VideoDocument | None:
        return self._store.get_video(video_id)

    def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        """Rank by the number of distinct matching query terms."""
        return search(self._store, query, top_k)

    def close(self) -> None:
        self._store.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()
