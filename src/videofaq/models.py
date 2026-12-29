"""Public records. All times are seconds from the start of the recording."""

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _Record(BaseModel):
    model_config = ConfigDict(
        frozen=True, str_strip_whitespace=True, allow_inf_nan=False
    )
    video_id: str = Field(min_length=1)


class VideoDocument(_Record):
    title: str = Field(min_length=1)
    source: str = Field(min_length=1)
    language: str | None = Field(default=None, min_length=1)
    source_url: str | None = Field(default=None, min_length=1)


class _Interval(BaseModel):
    model_config = ConfigDict(
        frozen=True, str_strip_whitespace=True, allow_inf_nan=False
    )
    start_time: float = Field(ge=0)
    end_time: float

    @model_validator(mode="after")
    def check_interval(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be greater than start_time")
        return self


class WordTimestamp(_Interval):
    word: str = Field(min_length=1)


class VideoCitation(_Interval, _Record):
    segment_id: int = Field(ge=1)


class TranscriptSegment(VideoCitation):
    text: str = Field(min_length=1)
    language: str | None = Field(default=None, min_length=1)
    speaker: str | None = Field(default=None, min_length=1)


class Chunk(_Interval, _Record):
    """A searchable passage of neighbouring segments, with everything needed to cite it."""

    chunk_id: str = Field(min_length=1)
    embedding_key: str | None = None
    position: int = Field(ge=1)
    title: str = Field(min_length=1)
    source: str = Field(min_length=1)
    source_url: str | None = None
    language: str | None = None
    segment_ids: tuple[int, ...] = Field(min_length=1)
    speakers: tuple[str, ...] = ()
    keywords: tuple[str, ...] = ()
    text: str = Field(min_length=1)

    @property
    def deep_link(self) -> str | None:
        return deep_link(self.source_url, self.start_time)


class SearchResult(TranscriptSegment):
    """The best matching moment. `chunk` holds the surrounding passage and metadata.

    Scores order the results of one query and are not comparable between queries.
    """

    score: float = Field(gt=0)
    similarity: float | None = None
    rerank_score: float | None = None
    chunk: Chunk

    @property
    def citation(self) -> VideoCitation:
        return VideoCitation.model_validate(self.model_dump())

    @property
    def deep_link(self) -> str | None:
        return deep_link(self.chunk.source_url, self.start_time)


class IngestReport(BaseModel):
    """What happened to each file of an import. Failures map a source to its error."""

    model_config = ConfigDict(frozen=True)
    imported: tuple[VideoDocument, ...] = ()
    skipped: tuple[str, ...] = ()
    failed: dict[str, str] = Field(default_factory=dict)


def deep_link(url: str | None, seconds: float) -> str | None:
    """Point a video URL at a moment, using YouTube's parameter or a media fragment."""
    if url is None:
        return None
    parts = urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.").removeprefix("m.")
    if host in {"youtube.com", "youtu.be"}:
        query = [(k, v) for k, v in parse_qsl(parts.query) if k != "t"]
        query.append(("t", f"{int(seconds)}s"))
        return urlunsplit(parts._replace(query=urlencode(query)))
    return urlunsplit(parts._replace(fragment=f"t={seconds:g}"))
