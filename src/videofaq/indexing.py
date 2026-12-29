"""Versioned vector writes. SQL remains the authority for completed uploads."""

import hashlib
import json
import math
from collections.abc import Sequence

from .config import EmbeddingSettings
from .embeddings import Embedder
from .storage import TranscriptStore
from .stores import VectorStore
from .stores.base import batches


def identity(provider: Embedder, settings: EmbeddingSettings) -> dict:
    return dict(
        model=provider.name,
        revision=str(getattr(provider, "revision", settings.revision)),
        configured_revision=settings.revision,
        normalize=settings.normalize,
        metric="cosine",
        requested_dimensions=settings.dimensions
        or getattr(provider, "dimensions", None),
        index_version=2,
    )


def signature(provider: Embedder, settings: EmbeddingSettings) -> str:
    return json.dumps(identity(provider, settings), sort_keys=True)


def embedding_key(model: str, dimensions: int) -> str:
    return hashlib.sha256(f"{model}:{dimensions}".encode()).hexdigest()


def checked(
    values: Sequence[float], dimension: int | None, normalize: bool
) -> list[float]:
    vector = list(map(float, values))
    if dimension is not None and len(vector) != dimension:
        raise ValueError(
            f"Expected embedding dimension {dimension}, got {len(vector)}. Check model and call reindex()"
        )
    norm = math.hypot(*vector)
    if not norm or not math.isfinite(norm):
        raise ValueError("Expected a nonzero finite embedding")
    return [v / norm for v in vector] if normalize else vector


def dimension_for(store: TranscriptStore, model: str) -> int | None:
    row = store.db.execute(
        "SELECT dimensions FROM embedding_models WHERE signature=?",
        (model,),
    ).fetchone()
    return row[0] if row else None


def index_video(
    db: TranscriptStore,
    video_id: str,
    vectors: VectorStore,
    embedder: Embedder,
    settings: EmbeddingSettings,
) -> bool:
    model = signature(embedder, settings)
    target = (vectors.name, model)
    if db.indexed_in(video_id) == target:
        return False
    db.set_indexed(video_id, vectors.name, None)
    meta = db.metadata(video_id)
    dim = identity(embedder, settings)["requested_dimensions"] or dimension_for(
        db, model
    )

    def encode(texts):
        nonlocal dim
        raw = embedder.embed_documents(texts)
        if len(raw) != len(texts):
            raise ValueError("Expected one embedding per input")
        rows = []
        for v in raw:
            rows.append(checked(v, dim, settings.normalize))
            dim = len(rows[-1])
        return rows

    chunks = db.chunks(video_id)
    for batch in batches(chunks, settings.batch_size):
        encoded = encode([f"{c.title}\n{c.text}" for c in batch])
        payload = [
            c.model_copy(update={"embedding_key": embedding_key(model, dim)})
            for c in batch
        ]
        vectors.upsert(payload, encoded)
    lines = db.segments(video_id)
    radius = meta.get("chunking", {}).get("context_window", 1)
    for start in range(0, len(lines), settings.batch_size):
        stop = min(start + settings.batch_size, len(lines))
        windows = [
            " ".join(s.text for s in lines[max(0, i - radius) : i + radius + 1])
            for i in range(start, stop)
        ]
        db.set_segment_vectors(
            video_id,
            [s.segment_id for s in lines[start:stop]],
            encode(windows),
            reset=start == 0,
        )
    with db.atomic():
        if dim is not None:
            db.db.execute(
                "INSERT OR IGNORE INTO embedding_models VALUES (?,?)", (model, dim)
            )
            if dimension_for(db, model) != dim:
                raise ValueError("Model dimension changed. Assign a new revision")
        db.metadata(video_id, meta | identity(embedder, settings) | {"dimensions": dim})
        db.set_indexed(video_id, *target)
    return True
