"""Group transcript segments into passages long enough to answer a question."""

import hashlib
import math
import re
from collections import Counter
from collections.abc import Callable, Sequence
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .embeddings import Embedder
from .models import Chunk, TranscriptSegment, VideoDocument
from .text import STOPWORDS, words

KEYWORDS = 8


class ChunkSettings(BaseModel):
    """Passage limits. A single segment longer than a limit is kept whole."""

    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)
    strategy: Literal["temporal", "token", "speaker", "semantic"] = "temporal"
    context_window: int = Field(1, ge=0, le=50)
    max_tokens: int = Field(256, ge=1)
    min_words: int = Field(0, ge=0)
    semantic_threshold: float = Field(0.5, ge=-1, le=1)
    max_seconds: float = Field(default=45, gt=0)
    min_seconds: float = Field(default=20, ge=0)
    overlap_seconds: float = Field(default=10, ge=0)
    pause_seconds: float = Field(default=2, gt=0)
    max_words: int = Field(default=200, ge=1)

    @model_validator(mode="after")
    def check_limits(self):
        if self.min_words > self.max_words:
            raise ValueError("min_words cannot exceed max_words")
        if max(self.min_seconds, self.overlap_seconds) >= self.max_seconds:
            raise ValueError(
                "min_seconds and overlap_seconds must be below max_seconds"
            )
        return self


class Chunker(Protocol):
    name: str

    def group(
        self, segments: Sequence[TranscriptSegment], settings: ChunkSettings
    ) -> Sequence[Sequence[int]]: ...


def build_chunks(
    document: VideoDocument,
    segments: Sequence[TranscriptSegment],
    settings: ChunkSettings | None = None,
    *,
    chunker: Chunker | None = None,
    embedder: Embedder | None = None,
    token_count: Callable[[str], int] | None = None,
) -> list[Chunk]:
    ordered = sorted(segments, key=lambda s: (s.start_time, s.segment_id))
    limits = settings or ChunkSettings()
    if chunker is not None:
        by_id = {s.segment_id: s for s in ordered}
        ids = [list(g) for g in chunker.group(ordered, limits)]
        positions = {sid: i for i, sid in enumerate(by_id)}
        if {sid for g in ids for sid in g} != set(by_id) or any(
            not g or g != list(dict.fromkeys(sorted(g, key=positions.get))) for g in ids
        ):
            raise ValueError(
                "Custom chunker must cover every cue in chronological, nonempty groups"
            )
        groups = [[by_id[i] for i in g] for g in ids]
    else:
        breaks = set()
        if limits.strategy == "semantic" and ordered:
            if embedder is None:
                raise ValueError("Semantic chunking needs an embedder")
            vectors = embedder.embed_documents([s.text for s in ordered])
            if len(vectors) != len(ordered):
                raise ValueError("Expected one embedding per segment")
            for i in range(1, len(vectors)):
                a, b = vectors[i - 1], vectors[i]
                norm = math.hypot(*a) * math.hypot(*b)
                if not norm or not math.isfinite(norm):
                    raise ValueError("Expected finite nonzero semantic embeddings")
                if (
                    sum(x * y for x, y in zip(a, b, strict=True)) / norm
                    < limits.semantic_threshold
                ):
                    breaks.add(ordered[i].segment_id)
        groups = _group(ordered, limits, breaks, token_count)
    keywords = _keywords([[s.text for s in group] for group in groups])
    return [
        Chunk(
            chunk_id=_chunk_id(document.video_id, position),
            position=position,
            **document.model_dump(),
            start_time=group[0].start_time,
            end_time=max(s.end_time for s in group),
            segment_ids=tuple(s.segment_id for s in group),
            speakers=tuple(dict.fromkeys(s.speaker for s in group if s.speaker)),
            keywords=terms,
            text=" ".join(s.text for s in group),
        )
        for position, (group, terms) in enumerate(zip(groups, keywords, strict=True), 1)
    ]


def _chunk_id(video_id: str, position: int) -> str:
    # Hexadecimal is a valid key in every supported store, unlike file names.
    return hashlib.sha256(f"{video_id}\0{position}".encode()).hexdigest()[:32]


def _group(
    segments: Sequence[TranscriptSegment],
    limits: ChunkSettings,
    breaks: set[int],
    token_count: Callable[[str], int] | None,
) -> list[list[TranscriptSegment]]:
    groups: list[list[TranscriptSegment]] = []
    current: list[TranscriptSegment] = []
    fresh = 0  # Segments in `current` that no earlier group contains.
    for segment in segments:
        if fresh:
            length = current[-1].end_time - current[0].start_time
            paused = segment.start_time - current[-1].end_time >= limits.pause_seconds
            full = (
                segment.end_time - current[0].start_time > limits.max_seconds
                or sum(len(s.text.split()) for s in [*current, segment])
                > limits.max_words
            )
            boundary = (
                limits.strategy == "speaker" and segment.speaker != current[-1].speaker
            ) or segment.segment_id in breaks
            if limits.strategy == "token":
                count = token_count or (lambda t: len(words(t)))
                full = (
                    full
                    or count(" ".join(s.text for s in [*current, segment]))
                    > limits.max_tokens
                )
            enough = sum(len(s.text.split()) for s in current) >= limits.min_words
            if full or boundary or (paused and length >= limits.min_seconds and enough):
                groups.append(current)
                # A long pause usually changes the subject, so carry nothing over it.
                current = [] if paused or boundary else _tail(current, segment, limits)
                if limits.strategy == "token":
                    while (
                        current
                        and count(" ".join(s.text for s in [*current, segment]))
                        > limits.max_tokens
                    ):
                        current.pop(0)
                fresh = 0
        current.append(segment)
        fresh += 1
    if current:
        groups.append(current)
    return groups


def _tail(
    group: list[TranscriptSegment], following: TranscriptSegment, limits: ChunkSettings
) -> list[TranscriptSegment]:
    tail: list[TranscriptSegment] = []
    count = len(following.text.split())
    for segment in reversed(group[1:]):
        count += len(segment.text.split())
        if (
            group[-1].end_time - segment.start_time > limits.overlap_seconds
            or following.end_time - segment.start_time > limits.max_seconds
            or count > limits.max_words
        ):
            break
        tail.insert(0, segment)
    return tail


def _keywords(passages: list[list[str]]) -> list[tuple[str, ...]]:
    """Pick the words and pairs that set each passage apart from the rest of the video."""
    counts = [Counter(_candidates(texts)) for texts in passages]
    spread = Counter(term for count in counts for term in count)
    chosen = []
    for count in counts:
        ranked = sorted(
            count,
            key=lambda t: (
                count[t]
                * (math.log((1 + len(counts)) / (1 + spread[t])) + 1)
                * (1.5 if " " in t else 1)
            ),
            reverse=True,  # Equal terms stay in the order they were said.
        )
        terms: list[str] = []
        for term in ranked:
            if not any(set(term.split()) & set(t.split()) for t in terms):
                terms.append(term)
            if len(terms) == KEYWORDS:
                break
        chosen.append(tuple(terms))
    return chosen


def _candidates(texts: list[str]):
    for text in texts:
        for phrase in re.split(r"[^\w\s'’-]+", text):
            found = [
                w if len(w) > 2 and w not in STOPWORDS and not w.isdigit() else None
                for w in words(phrase)
            ]
            yield from (w for w in found if w)
            yield from (
                f"{a} {b}" for a, b in zip(found, found[1:], strict=False) if a and b
            )
