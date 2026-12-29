import runpy
import sqlite3
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from videofaq import (
    FasterWhisper,
    OpenAIWhisper,
    SpeechSegment,
    Transcription,
    VideoFAQ,
    WordTimestamp,
)
from videofaq.cli import main


def test_media_example(tmp_path, monkeypatch, provider, capsys):
    path = tmp_path / "demo.mp4"
    path.touch()
    monkeypatch.setattr("videofaq.api.FasterWhisper", lambda: provider)
    monkeypatch.setattr(sys, "argv", ["media.py", str(path), "payment"])
    runpy.run_path("examples/media.py", run_name="__main__")
    output = capsys.readouterr().out
    assert "demo.mp4 [2.000-4.000s] Payment failed" in output
    assert "2.100-3.000s Payment" in output


def test_cli_missing_provider(monkeypatch, tmp_path, capsys):
    path = tmp_path / "demo.mp4"
    path.touch()
    monkeypatch.setitem(sys.modules, "whisper", None)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "videofaq",
            "--db",
            ":memory:",
            "ingest-media",
            str(path),
            "--provider",
            "whisper",
        ],
    )
    assert main() == 1
    assert "Install videofaq[whisper]" in capsys.readouterr().err


@pytest.fixture
def provider():
    return Mock(
        transcribe=Mock(
            return_value=Transcription(
                language="en",
                segments=[
                    SpeechSegment(text="Welcome", start_time=0, end_time=1),
                    SpeechSegment(
                        text="Payment failed",
                        start_time=2,
                        end_time=4,
                        words=[
                            WordTimestamp(word="Payment", start_time=2.1, end_time=3),
                            WordTimestamp(word="failed", start_time=3.1, end_time=3.8),
                        ],
                    ),
                ],
            )
        )
    )


def test_directory_search_and_reopen(tmp_path, provider):
    (tmp_path / "team").mkdir()
    for name in ["clip.MP4", "team/clip.MP4", "skip.txt"]:
        (tmp_path / name).touch()
    db = tmp_path / "video.db"
    with VideoFAQ(db) as rag:
        report = rag.ingest_media(tmp_path, transcriber=provider, word_timestamps=True)
        assert [d.video_id for d in report.imported] == ["clip.MP4", "team/clip.MP4"]
        assert provider.transcribe.call_count == 2
    with VideoFAQ(db) as rag:
        hits = rag.search("payment")
        assert len(hits) == 2
        hit = hits[1]
        assert (hit.language, hit.segment_id, hit.start_time, hit.end_time) == (
            "en",
            2,
            2,
            4,
        )
        assert rag.get_video(hit.video_id).source == "team/clip.MP4"
        assert rag.get_words(hit.video_id, 2) == list(
            provider.transcribe.return_value.segments[1].words
        )
        assert rag.get_words(hit.video_id, 1) == []


@pytest.mark.parametrize("suffix", [".mp4", ".webm"])
def test_video_to_searchable_transcript(tmp_path, provider, embedder, suffix):
    pytest.importorskip("numpy")
    path = tmp_path / f"meeting{suffix}"
    path.write_bytes(b"synthetic media for the fake transcriber")
    db = tmp_path / "meetings.db"
    with VideoFAQ(db, transcriber=provider, embedder=embedder) as app:
        report = app.ingest_media(path, video_id="meeting", word_timestamps=True)
        assert report.imported[0].video_id == "meeting"
        cues = app.get_transcript("meeting")
        assert [(c.segment_id, c.start_time, c.end_time, c.text) for c in cues] == [
            (1, 0, 1, "Welcome"),
            (2, 2, 4, "Payment failed"),
        ]
        assert app.get_chunks("meeting")[0].segment_ids == (1, 2)
        assert app.get_words("meeting", 2)[0].word == "Payment"
        assert embedder.documents == 3  # One passage and two timed cue windows.

    with VideoFAQ(db, transcriber=provider, embedder=embedder) as app:
        assert app.get_transcript("meeting") == cues
        assert app.get_transcript("missing") == []
        assert app.search("payment", mode="bm25")[0].segment_id == 2
        assert app.search("checkout", mode="semantic")[0].similarity > 0
        assert app.search("payment", explain=True).diagnostics.algorithm == "hybrid"
        repeat = app.ingest_media(path, video_id="meeting", word_timestamps=True)
        assert repeat.skipped == ("meeting",)
        provider.transcribe.assert_called_once_with(
            path, language="en", word_timestamps=True
        )
        assert embedder.documents == 3

    with VideoFAQ(db, authorized_video_ids=[]) as restricted:
        assert restricted.get_transcript("meeting") == []


def test_legacy_database_and_duplicate(tmp_path, provider):
    db = tmp_path / "legacy.db"
    conn = sqlite3.connect(db)
    conn.executescript("""
        CREATE TABLE videos(video_id TEXT PRIMARY KEY,title TEXT,source TEXT,language TEXT);
        CREATE TABLE segments(video_id TEXT,segment_id INTEGER,start_time REAL,end_time REAL,text TEXT,PRIMARY KEY(video_id,segment_id));
        INSERT INTO videos VALUES ('old','Old','old.srt',NULL);
        INSERT INTO segments VALUES ('old',1,0,1,'Payment');
    """)
    conn.close()
    path = tmp_path / "clip.wav"
    path.touch()
    with VideoFAQ(db) as rag:
        with pytest.raises(ValueError, match="already exists"):
            rag.ingest_media(path, video_id="old", transcriber=provider)
        provider.transcribe.assert_not_called()
        rag.ingest_media(path, video_id="new", transcriber=provider)
        assert {hit.video_id for hit in rag.search("payment")} == {"old", "new"}
        assert rag.get_words("old", 1) == rag.get_words("new", 2) == []


def test_directory_continues_and_resumes(tmp_path, provider):
    good = provider.transcribe.return_value
    for name in ["a.mp4", "b.mp4", "c.mp4"]:
        (tmp_path / name).write_text(name)
    provider.transcribe.side_effect = [good, OSError("bad audio"), good]
    with VideoFAQ(":memory:") as rag:
        report = rag.ingest_media(tmp_path, transcriber=provider)
        assert [d.video_id for d in report.imported] == ["a.mp4", "c.mp4"]
        assert report.failed == {"b.mp4": "Transcription failed for b.mp4: bad audio"}

        provider.transcribe.side_effect = [good]
        report = rag.ingest_media(tmp_path, transcriber=provider)
        assert [d.video_id for d in report.imported] == ["b.mp4"]
        assert report.skipped == ("a.mp4", "c.mp4") and not report.failed

        (tmp_path / "a.mp4").write_text("new cut")
        report = rag.ingest_media(tmp_path, transcriber=provider)
        assert "already exists" in report.failed["a.mp4"]
        provider.transcribe.side_effect = OSError("bad audio")
        with pytest.raises(RuntimeError, match="bad audio"):
            rag.ingest_media(tmp_path / "a.mp4", transcriber=provider, replace=True)
        assert rag.search("payment", video_ids=["a.mp4"])  # The old version stays.


def test_silent_recording(tmp_path):
    (tmp_path / "silent.mp4").touch()
    silent = Mock(transcribe=Mock(return_value=Transcription(language="en")))
    with VideoFAQ(tmp_path / "video.db") as rag:
        assert rag.ingest_media(tmp_path / "silent.mp4", transcriber=silent).imported
        assert rag.get_transcript("silent.mp4") == []
        assert rag.get_chunks("silent.mp4") == rag.search("anything") == []


def test_bad_inputs(tmp_path):
    with VideoFAQ(":memory:") as rag:
        with pytest.raises(FileNotFoundError):
            rag.ingest_media(tmp_path / "absent.wav")
        with pytest.raises(ValueError, match="No supported"):
            rag.ingest_media(tmp_path)
        path = tmp_path / "test.txt"
        path.touch()
        with pytest.raises(ValueError, match="Unsupported"):
            rag.ingest_media(path)
        (tmp_path / "test.mp4").touch()
        with pytest.raises(ValueError, match="single file"):
            rag.ingest_media(tmp_path, video_id="one")


def test_validation():
    with pytest.raises(ValidationError):
        WordTimestamp(word="hello", start_time=2, end_time=1)
    with pytest.raises(ValidationError):
        SpeechSegment(text=" ", start_time=1, end_time=2)


@pytest.mark.parametrize(
    ("module", "backend"),
    [("faster_whisper", FasterWhisper), ("whisper", OpenAIWhisper)],
)
def test_missing_extra(monkeypatch, module, backend, tmp_path):
    monkeypatch.setitem(sys.modules, module, None)
    with pytest.raises(RuntimeError, match="Install videofaq"):
        backend().transcribe(tmp_path / "test.wav")


def test_faster_whisper_cli(monkeypatch, tmp_path):
    module = Mock()
    monkeypatch.setitem(sys.modules, "faster_whisper", module)
    word = SimpleNamespace(word=" Hello", start=1, end=1.5)
    cue = SimpleNamespace(start=1, end=2, text=" Hello", words=[word])
    engine = module.WhisperModel.return_value
    engine.transcribe.side_effect = lambda *a, **kw: (
        iter([cue]),
        SimpleNamespace(language="en"),
    )
    db = tmp_path / "test.db"
    for name in ["a.wav", "b.wav"]:
        (tmp_path / name).touch()
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "videofaq",
            "--db",
            str(db),
            "ingest-media",
            str(tmp_path),
            "--word-timestamps",
            "--language",
            "en",
        ],
    )
    assert main() == 0
    module.WhisperModel.assert_called_once_with(
        "base.en", device="cpu", compute_type="int8"
    )
    engine.transcribe.assert_called_with(
        str(tmp_path / "b.wav"), language="en", word_timestamps=True, vad_filter=True
    )
    engine.transcribe.side_effect = IndexError
    with pytest.raises(ValueError, match="no audio track"):
        FasterWhisper().transcribe(tmp_path / "a.wav")
    with VideoFAQ(db) as rag:
        assert len(rag.search("hello")) == 2
        assert rag.get_words("b.wav", 1)[0].word == "Hello"


def test_openai_whisper(monkeypatch, tmp_path):
    module = Mock()
    monkeypatch.setitem(sys.modules, "whisper", module)
    engine = module.load_model.return_value
    engine.transcribe.return_value = {
        "language": "en",
        "segments": [
            {
                "text": " Hello",
                "start": 0,
                "end": 2,
                "words": [{"word": " Hello", "start": 0.1, "end": 1.9}],
            }
        ],
    }
    path = tmp_path / "hello.mov"
    path.touch()
    with VideoFAQ(":memory:") as rag:
        rag.ingest_media(path, transcriber=OpenAIWhisper("base"), word_timestamps=True)
        module.load_model.assert_called_once_with("base", device="cpu")
        engine.transcribe.assert_called_once_with(
            str(path), language="en", word_timestamps=True, fp16=False, verbose=None
        )
        assert rag.search("hello")[0].language == "en"
        assert rag.get_words(path.name, 1)[0].end_time == 1.9
