from pathlib import Path

import pytest
from pydantic import ValidationError

from videofaq import TranscriptSegment, VideoCitation, VideoFAQ
from videofaq.subtitles import parse_transcript

samples = Path(__file__).resolve().parents[1] / "examples"
launch = samples / "launch.srt"
training = samples / "training.vtt"


def test_srt():
    cues = parse_transcript(launch, "meeting", "en")
    assert len(cues) == 3
    assert cues[1] == TranscriptSegment(
        video_id="meeting",
        segment_id=2,
        start_time=12.25,
        end_time=17.8,
        text="A payment gateway failure will pause the rollout.",
        language="en",
    )


def test_vtt():
    cues = parse_transcript(training, "employees")
    assert len(cues) == 3
    assert cues[0].text == "Welcome to support training."
    assert cues[-1].end_time == 19.125


def test_bom_and_hours(tmp_path):
    path = tmp_path / "clip.VTT"
    path.write_bytes(
        b"\xef\xbb\xbfWEBVTT\r\n\r\n01:02:03.004 --> 01:02:05.100\r\nHello"
    )
    assert parse_transcript(path, "x")[0].start_time == 3723.004


@pytest.mark.parametrize(
    ("suffix", "content"),
    [
        ("srt", ""),
        ("vtt", "WEBVTT\n\nNOTE nothing"),
        ("srt", "broken"),
        ("vtt", "00:00.000 --> 00:01.000\nno header"),
        ("srt", "1\n00:61:00,000 --> 00:62:00,000\nbad minutes"),
        ("vtt", "WEBVTT\n\n00:04.000 --> 00:01.000\nbackwards"),
        ("srt", "1\n00:00:00,000 --> 00:00:01,000"),
        ("txt", "unsupported"),
    ],
)
def test_invalid(tmp_path, suffix, content):
    path = tmp_path / f"invalid.{suffix}"
    path.write_text(content, encoding="utf8")
    with pytest.raises(ValueError):
        parse_transcript(path, "x")


@pytest.mark.parametrize(
    ("start", "end"), [(-1, 0), (1, 1), (2, 1), (0, float("inf")), (float("nan"), 3)]
)
def test_interval(start, end):
    with pytest.raises(ValidationError):
        TranscriptSegment(
            video_id="x", segment_id=1, start_time=start, end_time=end, text="hello"
        )


def test_invalid_tail_is_atomic(tmp_path):
    path = tmp_path / "partial.srt"
    path.write_bytes(launch.read_bytes() + b"\n\n4\ninvalid\nbroken")
    with VideoFAQ(":memory:") as rag:
        with pytest.raises(ValueError):
            rag.ingest_transcript(path, "x")
        assert rag.get_video("x") is None
        assert not rag.search("payment")


def test_duplicate_and_persistence(tmp_path):
    db = tmp_path / "store.db"
    with VideoFAQ(db) as rag:
        doc = rag.ingest_transcript(launch, "x", title="Meeting", language="en")
        with pytest.raises(ValueError, match="already exists"):
            rag.ingest_transcript(training, "x")
    with VideoFAQ(db) as rag:
        assert rag.get_video("x") == doc
        assert doc.title == "Meeting" and doc.source == "launch.srt"
        assert rag.search("gateway")[0].language == "en"
        assert not rag.search("refund")


def test_retrieval():
    with VideoFAQ(":memory:") as rag:
        rag.ingest_transcript(training, "training")
        rag.ingest_transcript(launch, "launch")
        hits = rag.search("PAYMENT, gateway failure failure")
        assert [(h.video_id, h.score) for h in hits] == [("launch", 3), ("training", 1)]
        assert hits[0].citation == VideoCitation(
            video_id="launch", segment_id=2, start_time=12.25, end_time=17.8
        )
        assert rag.search("payment", top_k=1)[0].video_id == "launch"
        for query in ["pay", "unrelated", "   ", "?!"]:
            assert rag.search(query) == []
        with pytest.raises(ValueError, match="top_k"):
            rag.search("payment", 0)


def test_unicode():
    with VideoFAQ(":memory:") as rag:
        rag.ingest_transcript(training, "प्रशिक्षण")
        (hit,) = rag.search("पासवर्ड")
        assert hit.text == "पासवर्ड किसी के साथ साझा न करें।"
        assert hit.video_id == "प्रशिक्षण" and hit.start_time == 15
        assert not rag.search("किसा")
