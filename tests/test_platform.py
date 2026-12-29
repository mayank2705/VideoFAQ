import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest

from videofaq import (
    AnswerSettings,
    ChunkSettings,
    FastEmbedder,
    OpenAIEmbedder,
    QuerySettings,
    Selection,
    Settings,
    SQLiteMemory,
    VideoFAQ,
)
from videofaq.jobs import IngestionQueue

launch = Path("examples/launch.srt")
training = Path("examples/training.vtt")
question = "What happens if the payment gateway fails during deployment?"


def test_answer_and_abstention():
    with VideoFAQ(":memory:") as app:
        app.ingest_transcript(launch, "a")
        app.ingest_transcript(training, "b")
        result = app.ask(question)
        assert result.answer == "A payment gateway failure will pause the rollout."
        assert result.citations[0].start_time == 12.25
        assert not app.ask("What is the refund deadline?").citations
        assert not app.ask("How much is the refund?").citations
        assert not app.ask(question, video_ids=["b"]).citations
        with pytest.raises(ValueError):
            app.ask("")


def test_memory(tmp_path):
    path = tmp_path / "memory.db"
    with VideoFAQ(":memory:") as writer:
        assert writer.videos() == []
    db = tmp_path / "test.db"
    with closing(SQLiteMemory(path)) as mem, VideoFAQ(db, memory=mem) as app:
        app.ingest_transcript(launch, "a")
        app.ask("payment gateway", session_id="one")
    with closing(SQLiteMemory(path)) as mem, VideoFAQ(db, memory=mem) as app:
        assert app.ask("What happens if it fails?", session_id="one").citations
        assert not app.ask("What happens if it fails?", session_id="two").citations


class Selector:
    def estimate(self, *args):
        return 0.01

    def select(self, question, quotes, settings, timeout):
        assert timeout <= settings.timeout
        return Selection(index=200, tokens=1, cost=0.01)


def test_budget_and_invalid_selection():
    cfg = Settings(answers=AnswerSettings(retries=3, max_calls=2, max_cost=0.03))
    with VideoFAQ(":memory:", answer_provider=Selector(), config=cfg) as app:
        app.ingest_transcript(launch, "a")
        answer = app.ask(question)
        assert answer.llm_calls == 2 and answer.cost == 0.02
        assert answer.citations[0].segment_id == 2
        assert not app.ask("irrelevant").llm_calls


def test_cache_dimensions_and_repeated_import(embedder, tmp_path):
    cfg = Settings(query=QuerySettings(cache_size=2))
    with VideoFAQ(tmp_path / "cache.db", embedder=embedder, config=cfg) as app:
        app.ingest_transcript(launch, "a")
        n = embedder.documents
        app.ingest_transcript(launch, "a", replace=True)
        assert embedder.documents == n
        assert app.search("payment", explain=True).diagnostics.cache == "miss"
        assert app.search("payment", explain=True).diagnostics.cache == "hit"
        embedder.embed_query = lambda text: [1.0]
        with pytest.raises(ValueError, match="dimension"):
            app.search("hello")
        with pytest.raises(ValueError, match="dimension"):
            app.ingest_transcript(training, "a", replace=True)
        assert app.search("gateway", mode="bm25")
    assert not app._cache
    with pytest.raises(sqlite3.ProgrammingError):
        app.videos()


def test_missing_and_cloud(monkeypatch):
    monkeypatch.setitem(sys.modules, "fastembed", None)
    with pytest.raises(RuntimeError, match="embeddings"):
        FastEmbedder().embed_query("x")
    client = SimpleNamespace(
        embeddings=SimpleNamespace(
            create=lambda **kw: SimpleNamespace(
                data=[SimpleNamespace(embedding=[1], index=0)]
            )
        )
    )
    assert OpenAIEmbedder(client=client).embed_query("q") == [1]


def test_reindex_progress(tmp_path, embedder):
    path = tmp_path / "old.db"
    with VideoFAQ(path) as app:
        app.ingest_transcript(launch, "a")
        app.ingest_transcript(training, "b")
    with VideoFAQ(
        path, chunking=ChunkSettings(strategy="token", max_tokens=2), embedder=embedder
    ) as app:

        def stop(*args):
            raise RuntimeError("cancel")

        with pytest.raises(RuntimeError):
            app.reindex(stop)
        assert len(app.get_chunks("a")) == 1
        progress = []
        app.reindex(lambda *args: progress.append(args))
        assert progress == [("a", 1, 2), ("b", 2, 2)]
        assert len(app.get_chunks("a")) == 3
        assert app.sync() == []


def test_schema_one(tmp_path):
    db = tmp_path / "legacy.db"
    with VideoFAQ(db) as app:
        app.ingest_transcript(launch, "a")
    with closing(sqlite3.connect(db)) as conn:
        conn.executescript(
            "DROP TABLE collection; ALTER TABLE videos DROP COLUMN metadata; PRAGMA user_version=1;"
        )
    with VideoFAQ(db) as app:
        assert app.search("gateway")[0].segment_id == 2
        assert app.get_index_info()["schema"] == 2


def test_metadata_and_strategies(tmp_path, embedder):
    path = tmp_path / "who.vtt"
    path.write_text(
        "WEBVTT\n\n00:00.000 --> 00:02.000\n<v Alice>Payment\n\n00:02.000 --> 00:03.000\n<v Bob>login"
    )
    for strategy in ("speaker", "semantic"):
        with VideoFAQ(
            ":memory:", embedder=embedder, chunking=ChunkSettings(strategy=strategy)
        ) as app:
            app.ingest_transcript(path, "test")
            assert len(app.get_chunks("test")) == 2
            assert app.search("payment", language="en", speaker="Alice")
            assert not app.search("payment", speaker="Carol")


def test_queue_recovery(tmp_path):
    queue = tmp_path / "job.db"
    with closing(IngestionQueue(queue)) as jobs:
        j = jobs.enqueue(launch, "a")
        assert jobs.enqueue(launch, "a") == j
        with jobs.db:
            jobs.db.execute("UPDATE jobs SET state='running',lease=0")
    with closing(IngestionQueue(queue)) as jobs, VideoFAQ(":memory:") as app:
        assert jobs.run_one(app)
        assert jobs.status(j)["state"] == "done"
        bad = jobs.enqueue(training, "a")
        assert jobs.run_one(app, attempts=1)
        assert jobs.status(bad)["state"] == "failed"
        assert not jobs.run_one(app)


def test_graph_review():
    pytest.importorskip("langgraph")
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.types import Command

    from videofaq.workflow import build_graph

    with VideoFAQ(":memory:") as app:
        app.ingest_transcript(launch, "a")
        graph = build_graph(app, review=True, checkpointer=InMemorySaver())
        cfg = {"configurable": {"thread_id": "demo"}}
        assert graph.invoke({"question": question}, cfg)["__interrupt__"]
        assert graph.invoke(Command(resume=False), cfg)["response"].status == "rejected"


def test_service(tmp_path):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    from videofaq.service import create_app

    path = tmp_path / "api.db"
    with VideoFAQ(path) as app:
        app.ingest_transcript(launch, "a")
        app.ingest_transcript(training, "b")
    with TestClient(create_app({"one": (path, ["a"]), "two": (path, ["b"])})) as client:
        assert client.get("/ready").status_code == 200
        data = {"question": "gateway"}
        assert client.post("/search", json=data).status_code == 401
        assert not client.post(
            "/search", json=data, headers={"Authorization": "Bearer two"}
        ).json()
        assert (
            client.post(
                "/ask", json=data, headers={"Authorization": "Bearer one"}
            ).json()["citations"][0]["video_id"]
            == "a"
        )
