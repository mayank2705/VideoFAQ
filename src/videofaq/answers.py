"""Extractive QA. A model may select an evidence ID but cannot author claims."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from time import monotonic
from typing import TYPE_CHECKING, Protocol

from pydantic import BaseModel, ConfigDict, Field

from .config import AnswerSettings
from .models import VideoCitation
from .text import STOPWORDS, words

if TYPE_CHECKING:
    from .api import VideoFAQ


class Answer(BaseModel):
    model_config = ConfigDict(frozen=True)
    answer: str = "Insufficient evidence."
    citations: tuple[VideoCitation, ...] = ()
    llm_calls: int = 0
    tokens: int = 0
    cost: float = 0
    status: str = "insufficient"
    prompt_version: str = "1"


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    index: int | None = Field(ge=0)
    tokens: int = Field(ge=0)
    cost: float = Field(ge=0)


class AnswerProvider(Protocol):
    def estimate(
        self, question: str, quotes: list[str], settings: AnswerSettings
    ) -> float: ...
    def select(
        self, question: str, quotes: list[str], settings: AnswerSettings, timeout: float
    ) -> Selection: ...


class Memory(Protocol):
    def history(self, key: str, limit: int) -> list[str]: ...
    def append(self, key: str, question: str, limit: int) -> None: ...


class SQLiteMemory:
    """Bounded previous questions in a caller-owned database."""

    def __init__(self, path: str | Path):
        self.db = sqlite3.connect(path)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS questions(id INTEGER PRIMARY KEY, scope TEXT, question TEXT)"
        )
        self.db.execute("CREATE INDEX IF NOT EXISTS by_scope ON questions(scope,id)")

    def history(self, key: str, limit: int) -> list[str]:
        return [
            r[0]
            for r in self.db.execute(
                "SELECT question FROM questions WHERE scope=? ORDER BY id DESC LIMIT ?",
                (key, limit),
            )
        ]

    def append(self, key: str, question: str, limit: int) -> None:
        with self.db:
            self.db.execute(
                "INSERT INTO questions(scope,question) VALUES (?,?)", (key, question)
            )
            self.db.execute(
                "DELETE FROM questions WHERE scope=? AND id NOT IN (SELECT id FROM questions WHERE scope=? ORDER BY id DESC LIMIT ?)",
                (key, key, limit),
            )

    def close(self) -> None:
        self.db.close()


def _terms(text: str) -> set[str]:
    return set(words(text)) - STOPWORDS - {"during", "please"}


def _supported(question: str, text: str) -> bool:
    terms = _terms(question)
    if {"how", "much"} <= set(words(question)) or {"how", "many"} <= set(
        words(question)
    ):
        if not any(
            w.isnumeric()
            or w
            in "zero one two three four five six seven eight nine ten hundred thousand million percent dollars".split()
            for w in words(text)
        ):
            return False
    overlap = terms.intersection(words(text))
    if (
        not terms
        or len(overlap) < min(2, len(terms))
        or len(overlap) / len(terms) < 0.5
    ):
        return False
    if (
        terms.intersection(
            {"deadline", "price", "cost", "date", "name", "address", "number"}
        )
        - overlap
    ):
        return False
    return True


def answer(
    app: VideoFAQ,
    question: str,
    session_id: str | None,
    ids: list[str] | None,
    settings: AnswerSettings,
    provider: AnswerProvider | None,
    memory: Memory | None,
) -> Answer:
    if not isinstance(question, str) or not question.strip():
        raise ValueError("question must be nonblank")
    deadline = monotonic() + settings.timeout
    key = None
    query = question
    if session_id is not None:
        if not session_id.strip() or memory is None:
            raise ValueError(
                "Use a nonblank session_id and supply memory=SQLiteMemory(...)"
            )
        scope = json.dumps(
            [
                app._store.collection_id(),
                session_id,
                sorted(ids) if ids is not None else None,
                app._store.version(),
            ]
        )
        key = hashlib.sha256(scope.encode()).hexdigest()
        previous = memory.history(key, settings.history_size)
        if previous and set(words(question)) & {
            "it",
            "that",
            "they",
            "this",
            "then",
            "its",
        }:
            query = previous[0] + " " + question
    evidence = []
    seen = set()
    for hit in app.search(query, video_ids=ids):
        for cue in app._store.segments(hit.video_id, hit.chunk.segment_ids):
            citation = VideoCitation.model_validate(cue.model_dump())
            if citation not in seen and _supported(query, cue.text):
                evidence.append((cue.text, citation))
                seen.add(citation)
    evidence.sort(key=lambda pair: -len(_terms(query).intersection(words(pair[0]))))
    calls = tokens = 0
    cost = 0.0
    selected = 0 if evidence else None
    if evidence and provider and settings.max_calls:
        quotes = [text for text, _ in evidence]
        for _ in range(min(settings.max_calls, settings.retries + 1)):
            if tokens >= settings.max_tokens:
                break
            remaining_settings = settings.model_copy(
                update={"max_tokens": settings.max_tokens - tokens}
            )
            try:
                bound = provider.estimate(query, quotes, remaining_settings)
                remaining = deadline - monotonic()
                if remaining <= 0 or not 0 <= bound <= settings.max_cost - cost:
                    break
                calls += 1
                cost += bound
                result = Selection.model_validate(
                    provider.select(query, quotes, remaining_settings, remaining)
                )
                tokens += result.tokens
                cost += result.cost - bound
                if (
                    result.cost > bound
                    or tokens > settings.max_tokens
                    or monotonic() > deadline
                ):
                    break
                if result.index is None or result.index < len(evidence):
                    selected = result.index
                    break
            except (TimeoutError, ValueError, OSError, RuntimeError):
                continue
    if key and settings.history_size:
        memory.append(key, question, settings.history_size)
    usage = dict(
        llm_calls=calls,
        tokens=tokens,
        cost=cost,
        prompt_version=settings.prompt_version,
    )
    if selected is None:
        return Answer(**usage)
    text, citation = evidence[selected]
    return Answer(answer=text, citations=(citation,), status="quoted", **usage)
