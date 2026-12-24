"""Public records. All times are seconds from the start of the recording."""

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


class SearchResult(TranscriptSegment):
    score: int = Field(ge=1)

    @property
    def citation(self) -> VideoCitation:
        return VideoCitation.model_validate(self.model_dump())
