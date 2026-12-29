import sqlite3
from pathlib import Path

import pytest

from videofaq import ChunkSettings, TranscriptSegment, VideoDocument, VideoFAQ
from videofaq.chunking import build_chunks
from videofaq.models import deep_link

samples = Path(__file__).resolve().parents[1] / "examples"
document = VideoDocument(video_id="v", title="Review", source="v.mp4")


def cues(*rows):
    return [
        TranscriptSegment(
            video_id="v", segment_id=i, start_time=start, end_time=end, text=text
        )
        for i, (start, end, text) in enumerate(rows, 1)
    ]


def srt(path, *texts, step=4):
    path.write_text(
        "\n\n".join(
            f"{i}\n00:{i * step // 60:02}:{i * step % 60:02},000 --> "
            f"00:{i * step // 60:02}:{i * step % 60 + 3:02},000\n{text}"
            for i, text in enumerate(texts)
        ),
        encoding="utf-8",
    )
    return path


def ids(segments, **settings):
    chunks = build_chunks(document, segments, ChunkSettings(**settings))
    return [chunk.segment_ids for chunk in chunks]


def test_passages_overlap_and_respect_the_limit():
    segments = cues(*((i * 5, i * 5 + 5, f"line {i}") for i in range(24)))
    chunks = build_chunks(document, segments)
    assert chunks[0].segment_ids == tuple(range(1, 10))
    assert chunks[1].segment_ids[:3] == (8, 9, 10)
    assert all(c.end_time - c.start_time <= 45 for c in chunks)
    assert {i for c in chunks for i in c.segment_ids} == set(range(1, 25))
    assert len({c.chunk_id for c in chunks}) == len(chunks)
    assert build_chunks(document, segments) == chunks


def test_passage_boundaries():
    talk = cues((0, 12, "one"), (12, 24, "two"), (27, 35, "three"), (35, 40, "four"))
    assert ids(talk) == [(1, 2), (3, 4)]  # A pause starts a new passage.
    assert ids(talk, pause_seconds=5) == [(1, 2, 3, 4)]
    words = cues(*((i, i + 1, "a b c") for i in range(4)))
    assert ids(words, max_words=6, overlap_seconds=0) == [(1, 2), (3, 4)]
    assert ids(words, max_words=2) == [(1,), (2,), (3,), (4,)]
    assert ids(cues((0, 300, "long"), (300, 301, "short"))) == [(1,), (2,)]
    assert ids(cues((9, 10, "later"), (1, 2, "first"))) == [(2, 1)]
    assert ids([]) == []
    with pytest.raises(ValueError, match="below max_seconds"):
        ChunkSettings(max_seconds=5)


def test_metadata():
    chunk = build_chunks(
        document.model_copy(update={"source_url": "https://example.com/v.mp4"}),
        cues((1.5, 4, "The expired certificate broke it."), (4, 6, "Yes, 40 times.")),
    )[0]
    assert "expired certificate" in chunk.keywords
    assert not {"the", "yes", "40"} & set(chunk.keywords)
    assert chunk.title == "Review" and chunk.start_time == 1.5 and chunk.end_time == 6
    assert chunk.deep_link == "https://example.com/v.mp4#t=1.5"


def test_deep_links():
    youtube = "https://www.youtube.com/watch?v=abc&t=3s"
    assert deep_link(youtube, 75.9) == "https://www.youtube.com/watch?v=abc&t=75s"
    assert deep_link("https://youtu.be/abc", 5) == "https://youtu.be/abc?t=5s"
    assert deep_link(None, 5) is None


def test_questions(tmp_path):
    path = srt(
        tmp_path / "a.srt",
        "Welcome, what is the plan for the day",
        "The checkout outage was caused by an expired certificate.",
        "We will refund customers who were charged twice.",
        "So the rollout is delayed",
        "until the security review is finished in March.",
    )
    with VideoFAQ(":memory:") as faq:
        faq.ingest_transcript(path, "a")
        assert faq.search("refunds")[0].segment_id == 3
        assert faq.search("what is the certificate problem?")[0].segment_id == 2
        hit = faq.search("why was the rollout delayed until March?")[0]
        assert hit.segment_id == 4
        assert "finished in March" in hit.chunk.text
        assert (
            faq.search("what is it?") != []
        )  # Only filler words are kept as they are.
        for query in ['"', "NEAR(", "refund* OR", "text:refund", "a AND NOT b", "-"]:
            faq.search(query)


def test_limits_and_filter():
    with VideoFAQ(":memory:") as faq:
        for name in ["one", "two", "three"]:
            faq.ingest_transcript(samples / "launch.srt", name)
        assert len(faq.search("gateway")) == 3
        assert len(faq.search("gateway", 2)) == 2
        assert [h.video_id for h in faq.search("gateway", video_ids=["two"])] == ["two"]
        assert faq.search("gateway", video_ids=[]) == []


def test_changed_model_needs_sync(embedder, tmp_path):
    pytest.importorskip("numpy")
    db = tmp_path / "faq.db"
    with VideoFAQ(db) as faq:
        faq.ingest_transcript(samples / "launch.srt", "launch")
        with pytest.raises(ValueError, match="needs an embedder"):
            faq.sync()
    with VideoFAQ(db, embedder=embedder) as faq:
        assert faq.search("gateway")[0].segment_id == 2  # Keywords work before sync.
        assert faq.sync() == ["launch"]
    embedder.name = "toy-2"
    with VideoFAQ(db, embedder=embedder) as faq:
        with pytest.raises(ValueError, match="another model"):
            faq.search("gateway")
        assert faq.sync() == ["launch"]
        assert faq.search("gateway")


class Shelf:
    """A store that fails on demand."""

    def __init__(self, name="shelf"):
        self.name, self.items, self.broken = name, {}, False

    def upsert(self, chunks, vectors):
        self.items |= {c.chunk_id: c for c in chunks}
        if self.broken:
            raise OSError("connection lost")

    def search(self, vector, limit, video_ids):
        return [(c, 0.5) for c in self.items.values()][:limit]

    def delete(self, chunk_ids):
        for chunk_id in chunk_ids:
            self.items.pop(chunk_id, None)


def test_partial_upload_is_cleaned_up(embedder):
    shelf = Shelf()
    with VideoFAQ(":memory:", embedder=embedder, store=shelf) as faq:
        shelf.broken = True
        with pytest.raises(OSError):
            faq.ingest_transcript(samples / "launch.srt", "launch")
        assert shelf.items
        assert faq.delete_video("launch") and not shelf.items


def test_other_store_is_protected(embedder, tmp_path):
    db = tmp_path / "faq.db"
    with VideoFAQ(db, embedder=embedder, store=Shelf()) as faq:
        faq.ingest_transcript(samples / "launch.srt", "launch")
    with VideoFAQ(db) as faq:
        with pytest.raises(ValueError, match="indexed in shelf"):
            faq.delete_video("launch")
        with pytest.raises(ValueError, match="indexed in shelf"):
            faq.ingest_transcript(samples / "launch.srt", "launch", replace=True)
        assert faq.search("gateway")
    with pytest.raises(ValueError, match="needs an embedder"):
        VideoFAQ(db, store=Shelf())


def test_result_from_a_shared_store(embedder):
    shelf = Shelf()
    with VideoFAQ(":memory:", embedder=embedder, store=shelf) as writer:
        writer.ingest_transcript(samples / "launch.srt", "launch")
    with VideoFAQ(":memory:", embedder=embedder, store=shelf) as reader:
        (hit,) = reader.search("payment")
        assert hit.text == hit.chunk.text and hit.similarity == 0.5


def test_newer_database_is_refused(tmp_path):
    db = tmp_path / "new.db"
    connection = sqlite3.connect(db)
    connection.execute("PRAGMA user_version = 99")
    connection.close()
    with pytest.raises(ValueError, match="newer version"):
        VideoFAQ(db)
    db.unlink()  # The file is not left open.
