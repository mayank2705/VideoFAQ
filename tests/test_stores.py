"""One contract for every vector store.

Stores whose client library is missing are skipped. PostgreSQL also needs
VIDEOFAQ_TEST_POSTGRES, a connection string to a disposable database with pgvector.
Azure AI Search runs against a local imitation of its REST API.
"""

import os
import uuid
from pathlib import Path

import pytest

from videofaq import (
    AzureAISearchStore,
    ChromaStore,
    PgVectorStore,
    QdrantStore,
    VideoDocument,
    VideoFAQ,
)
from videofaq.chunking import build_chunks
from videofaq.models import TranscriptSegment
from videofaq.storage import TranscriptStore
from videofaq.stores import LocalStore

samples = Path(__file__).resolve().parents[1] / "examples"


pytestmark = pytest.mark.filterwarnings("ignore:Payload indexes have no effect")


@pytest.fixture(params=["local", "faiss", "qdrant", "chroma", "pgvector", "azure"])
def vectors(request, database):
    name = f"videofaq_{uuid.uuid4().hex[:8]}"
    if request.param == "local":
        pytest.importorskip("numpy")
        yield LocalStore(database)
    elif request.param == "faiss":
        pytest.importorskip("faiss")
        from videofaq.stores.faiss import FaissStore

        yield FaissStore(database)
    elif request.param == "qdrant":
        client = pytest.importorskip("qdrant_client").QdrantClient(":memory:")
        yield QdrantStore(client, name)
        client.close()
    elif request.param == "chroma":
        client = pytest.importorskip("chromadb").EphemeralClient()
        yield ChromaStore(client, name)
        client.delete_collection(name)
    elif request.param == "pgvector":
        psycopg = pytest.importorskip("psycopg")
        if not (address := os.environ.get("VIDEOFAQ_TEST_POSTGRES")):
            pytest.skip("VIDEOFAQ_TEST_POSTGRES is not set")
        with psycopg.connect(address, autocommit=True) as connection:
            yield PgVectorStore(connection, name)
            connection.execute(f"DROP TABLE IF EXISTS {name}")
    else:
        yield azure_store()[0]


def azure_store():
    pytest.importorskip("azure.search.documents")
    import requests
    from azure.core.credentials import AzureKeyCredential
    from azure.core.pipeline.transport import RequestsTransport
    from fake_azure import FakeAzure

    server, session = FakeAzure(), requests.Session()
    session.mount("https://", server)
    store = AzureAISearchStore(
        "https://example.search.windows.net",
        AzureKeyCredential("test"),
        transport=RequestsTransport(session=session, session_owner=False),
        retry_total=0,
    )
    return store, server


@pytest.fixture
def database():
    store = TranscriptStore(":memory:")
    yield store
    store.close()


@pytest.fixture
def chunks(database):
    """Three videos with one passage each, including awkward IDs and values."""
    made = []
    for video_id in ['team/it\'s, a "demo" (1).mp4', "plain", "other"]:
        document = VideoDocument(
            video_id=video_id,
            title="Demo",
            source="demo.mp4",
            language="en" if video_id == "plain" else None,
            source_url="https://youtu.be/abc" if video_id == "plain" else None,
        )
        segment = TranscriptSegment(
            video_id=video_id,
            segment_id=1,
            start_time=1.25,
            end_time=4.5,
            text=f"Payment gateway outage in {video_id}",
            speaker="Priya" if video_id == "plain" else None,
        )
        passages = build_chunks(document, [segment])
        database.add(document, [segment], passages)
        made += passages
    return made


def test_contract(vectors, chunks):
    assert vectors.search([1, 0, 0], 5, None) == []
    vectors.delete([chunks[0].chunk_id])
    vectors.upsert([], [])
    vectors.upsert(chunks, [[2, 0, 0], [3, 4, 0], [0, 0, 1]])

    found = vectors.search([1, 0, 0], 5, None)
    assert [chunk for chunk, _ in found] == chunks  # The full record survives.
    assert [score for _, score in found] == pytest.approx([1, 0.6, 0], abs=1e-3)
    assert len(vectors.search([1, 0, 0], 1, None)) == 1

    awkward, plain, other = (chunk.video_id for chunk in chunks)
    assert [c.video_id for c, _ in vectors.search([1, 0, 0], 5, [awkward])] == [awkward]
    assert [c.video_id for c, _ in vectors.search([0, 0, 1], 5, [plain, other])] == [
        other,
        plain,
    ]
    assert vectors.search([1, 0, 0], 5, []) == []

    vectors.upsert(chunks[:1], [[0, 1, 0]])
    found = vectors.search([0, 1, 0], 5, None)
    assert len(found) == 3 and found[0][0] == chunks[0]
    vectors.delete([chunks[0].chunk_id, "0" * 32])
    vectors.delete([])
    assert {c.video_id for c, _ in vectors.search([1, 0, 0], 5, None)} == {plain, other}


def test_many_passages(vectors, database):
    document = VideoDocument(video_id="long", title="Long", source="long.mp4")
    segments = [
        TranscriptSegment(
            video_id="long", segment_id=i, start_time=i, end_time=i + 60, text=f"n{i}"
        )
        for i in range(1, 601)
    ]
    passages = build_chunks(document, segments)
    assert len(passages) == 600
    database.add(document, segments, passages)
    vectors.upsert(passages, [[1, i / 600, 0] for i in range(600)])
    assert vectors.search([1, 0, 0], 1, None)[0][0] == passages[0]
    vectors.delete([p.chunk_id for p in passages[:599]])
    assert [c for c, _ in vectors.search([1, 0, 0], 5, None)] == passages[599:]


def test_video_lifecycle(vectors, embedder, tmp_path):
    backend = "faiss" if type(vectors).__name__ == "FaissStore" else "sqlite"
    if isinstance(vectors, LocalStore):
        vectors = None
    path = tmp_path / "faq.db"
    with VideoFAQ(
        path, embedder=embedder, store=vectors, vector_backend=backend
    ) as faq:
        faq.ingest_transcript(samples / "launch.srt", "launch")
        faq.ingest_transcript(samples / "training.vtt", "training")
        hit = faq.search("is something broken?")[0]  # The word is in neither video.
        assert hit.video_id == "launch" and 2 in hit.chunk.segment_ids
        assert hit.similarity > 0.5
        only = faq.search("is something broken?", video_ids=["training"])
        assert {h.video_id for h in only} == {"training"}
        assert faq.search("weather", min_similarity=0.999) == []
        assert faq.sync() == []

        faq.ingest_transcript(samples / "training.vtt", "launch", replace=True)
        assert {h.chunk.title for h in faq.search("payment")} == {"training"}
        assert faq.delete_video("launch") and not faq.delete_video("launch")
        assert {h.video_id for h in faq.search("payment")} == {"training"}


def test_azure_rejection_can_be_retried(embedder):
    store, server = azure_store()
    with VideoFAQ(":memory:", embedder=embedder, store=store) as faq:
        server.reject = True
        with pytest.raises(RuntimeError, match="quota exceeded"):
            faq.ingest_transcript(samples / "launch.srt", "launch")
        assert faq.get_video("launch")
        server.reject = False
        assert faq.sync() == ["launch"]
        assert len(server.documents["videofaq"]) == 1
