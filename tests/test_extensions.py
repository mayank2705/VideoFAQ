from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from test_search import Shelf

from videofaq import ChatSelector, ChunkSettings, Settings, VideoFAQ
from videofaq.cli import main

sample = Path("examples/launch.srt")


def test_selector():
    client = Mock()
    reply = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content='{"index":null}'))],
        usage=SimpleNamespace(completion_tokens=4),
    )
    client.with_options.return_value.chat.completions.create.return_value = reply
    with VideoFAQ(
        ":memory:", answer_provider=ChatSelector(client, "local", call_cost_bound=0)
    ) as app:
        app.ingest_transcript(sample, "a")
        answer = app.ask("gateway failure")
        assert not answer.citations and answer.tokens == 4
        reply.choices[0].message.content = '{"index":0,"answer":"invented"}'
        assert app.ask("gateway failure").answer.startswith("A payment")


def test_external_guard(embedder):
    shelf = Shelf()
    with VideoFAQ(":memory:", store=shelf, embedder=embedder) as app:
        app.ingest_transcript(sample, "a")
    embedder.revision = "changed"
    with VideoFAQ(":memory:", store=shelf, embedder=embedder) as reader:
        with pytest.raises(ValueError, match="another model"):
            reader.search("gateway")


def test_custom_and_rerank():
    class Separate:
        name = "one"

        def group(self, segments, settings):
            return [[s.segment_id] for s in segments]

    class Rank:
        def score(self, query, passages):
            return list(range(len(passages)))

    with VideoFAQ(":memory:", chunker=Separate(), reranker=Rank()) as app:
        app.ingest_transcript(sample, "a")
        hits = app.search("launch gateway", explain=True)
        assert len(hits) == 3 and hits[0].rerank_score == 2
        assert len(app.get_chunks("a")) == 3
        bad = Mock()
        bad.search.return_value = hits
        with VideoFAQ(":memory:", retriever=bad, authorized_video_ids=["b"]) as reader:
            with pytest.raises(ValueError, match="scope"):
                reader.search("gateway")
            bad.search.assert_called_once_with("gateway", 5, video_ids=["b"])


def test_plan(tmp_path, embedder):
    db = tmp_path / "a.db"
    with VideoFAQ(db, embedder=embedder) as app:
        app.ingest_transcript(sample, "a")
        assert app.plan_reindex() == {"a": []}
    with VideoFAQ(
        db, embedder=embedder, config=Settings(chunking=ChunkSettings(context_window=0))
    ) as app:
        assert app.plan_reindex() == {"a": ["rechunk", "embed"]}


def test_cli_extensions(tmp_path, monkeypatch, capsys):
    import sys

    for command in (
        ["ingest", str(sample), "--video-id", "a"],
        ["info"],
        ["search", "gateway", "--explain"],
        ["ask", "gateway"],
    ):
        monkeypatch.setattr(
            sys, "argv", ["videofaq", "--db", str(tmp_path / "x.db"), *command]
        )
        assert main() == 0
    out = capsys.readouterr()
    assert "a#2" in out.out and "bm25" in out.err
