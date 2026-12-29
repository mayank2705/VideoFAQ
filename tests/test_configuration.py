import sys
from pathlib import Path

import pytest

from videofaq import ChunkSettings, Settings, VideoFAQ

sample = Path("examples/launch.srt")


def test_settings(tmp_path, monkeypatch):
    pytest.importorskip("yaml")
    path = tmp_path / "config.yml"
    path.write_text("query:\n  top_k: 7\n  mode: hybrid\n")
    monkeypatch.setenv("VIDEOFAQ_QUERY__TOP_K", "2")
    cfg = Settings.load(path, query={"mode": "bm25"})
    assert cfg.query.top_k == 2
    with VideoFAQ(":memory:", config=cfg, retrieval_mode="keyword") as app:
        assert app.get_config()["query"]["mode"] == "keyword"
        assert app.validate_config()
        assert "keyword" in app.get_capabilities()["modes"]
        app.ingest_transcript(sample, "a")
        assert app.search("gateway")[0].score == 1
    with pytest.raises(ValueError):
        Settings.load(path, query={"bad": 1})


def test_preflight(tmp_path):
    path = tmp_path / "new.db"
    with pytest.raises(ValueError, match="embedder"):
        VideoFAQ(path, retrieval_mode="semantic")
    assert not path.exists()
    with pytest.raises(ValueError):
        ChunkSettings(max_seconds=float("inf"))


def test_default_import_is_lightweight():
    import subprocess

    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys,videofaq; assert not set(sys.modules).intersection({'numpy','fastapi','langgraph','fastembed','whisper','yaml'})",
        ],
        check=True,
    )


def test_explain_and_scope(embedder):
    with VideoFAQ(":memory:", embedder=embedder, authorized_video_ids=["a"]) as app:
        for name in ("a", "b"):
            app.ingest_transcript(sample, name)
        hits = app.search("payment", explain=True)
        assert [h.video_id for h in hits] == ["a"]
        assert hits.diagnostics.dimensions == 5
        assert hits.diagnostics.candidates[0].bm25 is not None
        assert "payment" not in hits.diagnostics.model_dump_json()
        assert app.search("payment", video_ids=["b"]) == []
        assert app.search("payment", mode="semantic")[0].similarity is not None


def test_revision_and_rollback(tmp_path, embedder):
    db = tmp_path / "a.db"
    with VideoFAQ(db, embedder=embedder) as app:
        app.ingest_transcript(sample, "a")
        info = app.get_index_info()
        assert app.sync() == []
        assert info["videos"]["a"]["dimensions"] == 5
    embedder.revision = "new"
    with VideoFAQ(db, embedder=embedder) as app:
        with pytest.raises(ValueError, match="sync"):
            app.search("payment")
        embedder.embed_documents = lambda texts: [[float("nan")]] * len(texts)
        with pytest.raises(ValueError):
            app.reindex()
        assert app.get_index_info() == info
    with VideoFAQ(db) as app:
        assert app.search("payment")


def test_hindi_and_controls(tmp_path):
    path = tmp_path / "hi.srt"
    path.write_text("1\n00:00:00,000 --> 00:00:03,000\nपेमेंट गेटवे फेल हुआ", encoding="utf8")
    with VideoFAQ(":memory:") as app:
        app.ingest_transcript(path, "hi", language="hi")
        for mode in ("keyword", "bm25"):
            assert app.search("पेमेंट गेटवे", mode=mode)[0].text == "पेमेंट गेटवे फेल हुआ"
            assert not app.search("प", mode=mode)
