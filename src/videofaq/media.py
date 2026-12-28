"""Local media discovery and optional, reusable CPU transcription providers."""

from functools import cached_property
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel, Field

from .models import WordTimestamp, _Interval

EXTENSIONS = {
    ".mp4",
    ".mkv",
    ".mov",
    ".webm",
    ".avi",
    ".wav",
    ".mp3",
    ".flac",
    ".m4a",
    ".ogg",
}


def media_files(path: Path) -> list[Path]:
    if not path.exists():
        raise FileNotFoundError(path)
    if path.is_file():
        if path.suffix.lower() not in EXTENSIONS:
            raise ValueError(f"Unsupported media: {path.name}")
        return [path]
    files = sorted(
        (
            p
            for p in path.rglob("*")
            if p.suffix.lower() in EXTENSIONS and p.is_file() and not p.is_symlink()
        ),
        key=lambda p: p.as_posix(),
    )
    if not files:
        raise ValueError(f"No supported media in {path}")
    return files


class SpeechSegment(_Interval):
    text: str = Field(min_length=1)
    words: tuple[WordTimestamp, ...] = ()


class Transcription(BaseModel):
    language: str | None = None
    segments: tuple[SpeechSegment, ...] = Field(min_length=1)


class Transcriber(Protocol):
    def transcribe(
        self, path: Path, *, language: str | None, word_timestamps: bool
    ) -> Transcription: ...


def _word(word: str, start: float, end: float) -> WordTimestamp:
    return WordTimestamp(word=word, start_time=start, end_time=end)


class FasterWhisper:
    def __init__(self, model: str = "tiny"):
        self.model = model

    @cached_property
    def _engine(self):
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "Install videofaq[faster-whisper] for Faster-Whisper"
            ) from exc
        return WhisperModel(self.model, device="cpu", compute_type="int8")

    def transcribe(
        self, path: Path, *, language: str | None = None, word_timestamps: bool = False
    ) -> Transcription:
        segments, info = self._engine.transcribe(
            str(path), language=language, word_timestamps=word_timestamps
        )
        return Transcription(
            language=info.language,
            segments=tuple(
                SpeechSegment(
                    text=s.text,
                    start_time=s.start,
                    end_time=s.end,
                    words=tuple(
                        _word(w.word, w.start, w.end)
                        for w in (s.words or ())
                        if w.end > w.start
                    )
                    if word_timestamps
                    else (),
                )
                for s in segments
                if s.text.strip()
            ),
        )


class OpenAIWhisper:
    """Local openai-whisper model. Requires ffmpeg on PATH."""

    def __init__(self, model: str = "tiny"):
        self.model = model

    @cached_property
    def _engine(self):
        try:
            import whisper
        except ImportError as exc:
            raise RuntimeError("Install videofaq[whisper] for OpenAI Whisper") from exc
        return whisper.load_model(self.model, device="cpu")

    def transcribe(
        self, path: Path, *, language: str | None = None, word_timestamps: bool = False
    ) -> Transcription:
        result = self._engine.transcribe(
            str(path),
            language=language,
            word_timestamps=word_timestamps,
            fp16=False,
            verbose=None,
        )
        return Transcription(
            language=result["language"],
            segments=tuple(
                SpeechSegment(
                    text=s["text"],
                    start_time=s["start"],
                    end_time=s["end"],
                    words=tuple(
                        _word(w["word"], w["start"], w["end"])
                        for w in s.get("words", ())
                        if w["end"] > w["start"]
                    )
                    if word_timestamps
                    else (),
                )
                for s in result["segments"]
                if s["text"].strip()
            ),
        )
