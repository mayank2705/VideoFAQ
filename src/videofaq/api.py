from pathlib import Path
from types import TracebackType
from typing import Self

from .media import FasterWhisper, Transcriber, media_files
from .models import SearchResult, TranscriptSegment, VideoDocument, WordTimestamp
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

    def ingest_media(
        self,
        path: str | Path,
        *,
        video_id: str | None = None,
        transcriber: Transcriber | None = None,
        language: str | None = None,
        word_timestamps: bool = False,
    ) -> list[VideoDocument]:
        """Transcribe one recording or a directory tree. Commit each file independently."""
        root = Path(path)
        files = media_files(root)
        directory = root.is_dir()
        if directory and video_id is not None:
            raise ValueError("video_id is only valid for a single file")
        provider = transcriber if transcriber is not None else FasterWhisper()
        documents = []
        for file in files:
            source = file.relative_to(root).as_posix() if directory else file.name
            key = source if video_id is None else video_id.strip()
            if not key:
                raise ValueError("video_id must not be blank")
            if self.get_video(key):
                raise ValueError(f"Video already exists: {key}")
            try:
                result = provider.transcribe(
                    file, language=language, word_timestamps=word_timestamps
                )
            except Exception as exc:
                raise RuntimeError(f"Transcription failed for {source}: {exc}") from exc
            doc = VideoDocument(
                video_id=key,
                title=file.stem,
                source=source,
                language=result.language or language,
            )
            segments = [
                TranscriptSegment(
                    video_id=doc.video_id,
                    segment_id=i,
                    start_time=s.start_time,
                    end_time=s.end_time,
                    text=s.text,
                    language=doc.language,
                )
                for i, s in enumerate(result.segments, 1)
            ]
            words = {
                i: s.words
                for i, s in enumerate(result.segments, 1)
                if word_timestamps and s.words
            }
            self._store.add(doc, segments, words)
            documents.append(doc)
        return documents

    def get_words(self, video_id: str, segment_id: int) -> list[WordTimestamp]:
        """Return ordered word timings, or an empty list if unavailable."""
        return self._store.get_words(video_id, segment_id)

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
