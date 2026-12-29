from __future__ import annotations

import hashlib
import math
from collections import OrderedDict
from collections.abc import Callable, Sequence
from contextlib import nullcontext
from pathlib import Path
from time import perf_counter
from types import TracebackType
from typing import Literal, Self

from .answers import Answer, AnswerProvider, Memory, answer
from .chunking import Chunker, ChunkSettings, build_chunks
from .config import Mode, QuerySettings, Settings, SpeechSettings
from .embeddings import Embedder, FastEmbedder, OpenAIEmbedder
from .indexing import (
    checked,
    dimension_for,
    embedding_key,
    identity,
    index_video,
    signature,
)
from .media import FasterWhisper, OpenAIWhisper, Transcriber, media_files
from .models import (
    Chunk,
    IngestReport,
    SearchResult,
    TranscriptSegment,
    VideoDocument,
    WordTimestamp,
)
from .retrieval import Candidate, Diagnostics, ExplainedResults, Reranker, Retriever
from .search import search
from .storage import SCHEMA_VERSION, TranscriptStore
from .stores import LocalStore, VectorStore
from .stores.faiss import FaissStore
from .subtitles import parse_transcript
from .text import content_words, words

_DEFAULT = object()


class VideoFAQ:
    """A searchable video collection. Use as a context manager or call close().

    Search uses keywords alone unless an `embedder` is given. Embeddings are kept in
    the same SQLite file, or in `store` if you pass one.
    """

    def __init__(
        self,
        database_path: str | Path = "video.db",
        *,
        embedder: Embedder | None = None,
        store: VectorStore | None = None,
        chunking: ChunkSettings | None = None,
        config: Settings | None = None,
        retrieval_mode: Mode | None = None,
        embedding_provider: Literal["local", "openai"] | None = None,
        transcriber: Transcriber | None = None,
        chunker: Chunker | None = None,
        token_count: Callable[[str], int] | None = None,
        retriever: Retriever | None = None,
        reranker: Reranker | None = None,
        authorized_video_ids: Sequence[str] | None = None,
        answer_provider: AnswerProvider | None = None,
        memory: Memory | None = None,
        vector_backend: Literal["sqlite", "faiss"] | None = None,
    ):
        data = (config or Settings()).model_dump()
        if chunking is not None:
            data["chunking"] = chunking.model_dump()
        if retrieval_mode is not None:
            data["query"]["mode"] = retrieval_mode
        if embedding_provider is not None:
            data["embedding"]["provider"] = embedding_provider
        self._config = Settings.model_validate(data)
        self._chunking = self._config.chunking
        self._chunker, self._token_count = chunker, token_count
        self._authorized = _ids(authorized_video_ids)
        self._retriever, self._reranker = retriever, reranker
        self._answer_provider, self._memory = answer_provider, memory
        self._transcriber = transcriber
        self._cache = OrderedDict()
        e = self._config.embedding
        self._owns_embedder = embedder is None
        if embedder is None and e.provider == "local":
            embedder = FastEmbedder(
                e.model or "BAAI/bge-small-en-v1.5",
                device=e.device,
                batch_size=e.batch_size,
                revision=e.revision,
            )
        if embedder is None and e.provider == "openai":
            embedder = OpenAIEmbedder(
                e.model or "text-embedding-3-small",
                dimensions=e.dimensions,
                revision=e.revision,
            )
        backend = vector_backend or self._config.vector_backend
        if backend not in ("sqlite", "faiss") or (
            backend == "faiss" and embedder is None and store is None
        ):
            raise ValueError("Choose sqlite or supply an embedder for faiss")
        self._embedder, self._vectors = embedder, store
        self.validate_config()
        if e.eager and isinstance(embedder, FastEmbedder):
            _ = embedder._engine
        self._store = TranscriptStore(database_path)
        if embedder is not None and store is None:
            self._vectors = (FaissStore if backend == "faiss" else LocalStore)(
                self._store
            )
        try:
            for video_id in self._scope(self._store.unchunked()):
                with self._store.atomic():
                    self._store.add_chunks(
                        self._chunks(
                            self._store.get_video(video_id),
                            self._store.segments(video_id),
                        )
                    )
                    self._store.metadata(video_id, self._metadata())
        except BaseException:
            self.close()
            raise

    def validate_config(self) -> bool:
        if self._embedder is None and (
            self._vectors is not None
            or self._config.query.mode in ("semantic", "hybrid")
            or self._chunking.strategy == "semantic"
        ):
            raise ValueError(
                "Vector or semantic processing needs an embedder. Pass embedder= or embedding_provider='local'"
            )
        for obj, methods in [
            (self._vectors, ("upsert", "search", "delete")),
            (self._embedder, ("embed_query", "embed_documents")),
            (self._chunker, ("group",)),
            (self._transcriber, ("transcribe",)),
            (self._retriever, ("search",)),
            (self._reranker, ("score",)),
            (self._answer_provider, ("select", "estimate")),
            (self._memory, ("history", "append")),
        ]:
            if obj is not None and any(
                not callable(getattr(obj, m, None)) for m in methods
            ):
                raise ValueError(f"{type(obj).__name__} must implement {methods}")
        for obj in (self._embedder, self._vectors, self._chunker):
            if obj is not None and (
                not isinstance(getattr(obj, "name", None), str) or not obj.name.strip()
            ):
                raise ValueError("Supply a stable nonblank provider name")
        return True

    def get_config(self) -> dict:
        data = self._config.model_dump()
        data["answers"].pop("prompt")
        data["vector_backend"] = type(self._vectors).__name__ if self._vectors else None
        data["embedding"]["provider"] = (
            type(self._embedder).__name__ if self._embedder else None
        )
        if self._embedder:
            data["embedding"].update(identity(self._embedder, self._config.embedding))
        if self._chunker:
            data["chunking"]["strategy"] = self._chunker.name
        if self._transcriber:
            data["speech"]["provider"] = type(self._transcriber).__name__
        return data

    def get_capabilities(self) -> dict:
        return {
            "modes": ["bm25", "keyword"]
            + (["semantic", "hybrid"] if self._embedder else []),
            "vector_backend": type(self._vectors).__name__ if self._vectors else None,
            "custom_retrieval": self._retriever is not None,
            "reranking": self._reranker is not None,
            "session_memory": self._memory is not None,
            "answer_provider": self._answer_provider is not None,
        }

    def get_index_info(self) -> dict:
        videos = {}
        for v in self.videos():
            dest, model = self._store.indexed_in(v.video_id)
            videos[v.video_id] = self._store.metadata(v.video_id) | {
                "fingerprint": self._store.content_hash(v.video_id),
                "store": dest.split(":")[0] if dest else None,
                "indexed": model is not None,
            }
        return {
            "schema": SCHEMA_VERSION,
            "collection_version": self._store.version(),
            "videos": videos,
        }

    def plan_reindex(self) -> dict[str, list[str]]:
        """Compare the requested configuration with the last successful write."""
        plan = {}
        for video in self.videos():
            key = video.video_id
            meta = self._store.metadata(key)
            dest, model = self._store.indexed_in(key)
            changes = []
            if meta.get("speech") and self._transcriber is None:
                s = self._config.speech
                old = meta["speech"]
                if old["provider"] != (
                    "FasterWhisper"
                    if s.provider == "faster-whisper"
                    else "OpenAIWhisper"
                ) or any(
                    old.get(k) != v
                    for k, v in s.model_dump().items()
                    if k in old and k != "provider" and v is not None
                ):
                    changes.append("retranscribe")
            if any(meta.get(k) != v for k, v in self._metadata().items()):
                changes.append("rechunk")
            if self._embedder and (
                model != signature(self._embedder, self._config.embedding)
                or "rechunk" in changes
            ):
                changes.append("embed")
            if self._vectors and dest != self._vectors.name:
                changes.append("rebuild vector store")
            plan[key] = changes
        return plan

    def _metadata(self) -> dict:
        return {
            "chunking": self._chunking.model_dump(),
            "chunker": self._chunker.name if self._chunker else None,
            "token_counter": getattr(self._token_count, "__qualname__", None),
            "semantic_model": signature(self._embedder, self._config.embedding)
            if self._chunking.strategy == "semantic"
            else None,
            "index_version": 2,
        }

    def _chunks(self, doc, segments):
        return build_chunks(
            doc,
            segments,
            self._chunking,
            chunker=self._chunker,
            embedder=self._embedder,
            token_count=self._token_count,
        )

    def _speech_provider(self):
        if self._transcriber is None:
            s = self._config.speech
            if s.provider == "whisper":
                self._transcriber = OpenAIWhisper(s.model, device=s.device)
            elif s == SpeechSettings():
                self._transcriber = FasterWhisper()
            else:
                self._transcriber = FasterWhisper(
                    s.model,
                    device=s.device,
                    compute_type=s.compute_type or "int8",
                    batch_size=s.batch_size,
                )
        return self._transcriber

    def ingest_transcript(
        self,
        path: str | Path,
        video_id: str,
        *,
        title: str | None = None,
        language: str | None = "en",
        source_url: str | None = None,
        replace: bool = False,
    ) -> VideoDocument:
        """Import a complete transcript. An existing video ID needs `replace=True`."""
        path = Path(path)
        document = VideoDocument(
            video_id=video_id,
            source=path.name,
            title=title or path.stem,
            language=language,
            source_url=source_url,
        )
        if replace:
            dest, _ = self._store.indexed_in(document.video_id)
            if dest not in (None, "local") and (
                self._vectors is None or self._vectors.name != dest
            ):
                raise ValueError(f"Video is indexed in {dest}. Open with that store")
        digest = _file_hash(path)
        if (
            replace
            and self.get_video(document.video_id) == document
            and digest == self._store.content_hash(document.video_id)
        ):
            previous = self._store.metadata(document.video_id)
            if all(previous.get(k) == v for k, v in self._metadata().items()):
                self._index(document.video_id)
                return document
        segments = parse_transcript(path, document.video_id, document.language)
        self._save(document, segments, digest, replace=replace)
        return document

    def ingest_media(
        self,
        path: str | Path,
        *,
        video_id: str | None = None,
        transcriber: Transcriber | None = None,
        language: str | None | object = _DEFAULT,
        word_timestamps: bool | None = None,
        source_url: str | None = None,
        replace: bool = False,
    ) -> IngestReport:
        """Transcribe one recording or a directory tree.

        The speech provider decodes the audio. VideoFAQ saves timed cues and
        passages, builds the text index and, when configured, embeds both
        passages and cue windows. Use get_transcript() to read the saved cues.

        Files that are already imported and unchanged are skipped. A changed file
        needs `replace=True`. A single file raises its error. In a directory, each
        failure is reported and the remaining files continue.
        """
        root = Path(path)
        files = media_files(root)
        directory = root.is_dir()
        if directory and (video_id is not None or source_url is not None):
            raise ValueError("video_id and source_url are only valid for a single file")
        provider = transcriber if transcriber is not None else self._speech_provider()
        speech = self._config.speech
        if language is _DEFAULT:
            language = speech.language
        if word_timestamps is None:
            word_timestamps = speech.word_timestamps
        details = {
            "provider": type(provider).__name__,
            "language": language,
            "word_timestamps": word_timestamps,
        }
        for attr in ("model", "device", "compute_type", "batch_size", "revision"):
            value = getattr(provider, attr, None)
            if isinstance(value, (int, str)):
                details[attr] = value
        imported, skipped, failed = [], [], {}
        for file in files:
            source = file.relative_to(root).as_posix() if directory else file.name
            key = source if video_id is None else video_id.strip()
            if not key:
                raise ValueError("video_id must not be blank")
            try:
                content_hash = _file_hash(file)
                if self._store.content_hash(key) == content_hash and not replace:
                    previous = self._store.metadata(key).get("speech")
                    if previous and previous != details:
                        raise ValueError(
                            "Transcription settings changed. Use replace=True to retranscribe"
                        )
                    self._index(key)
                    skipped.append(key)
                    continue
                if self.get_video(key) and not replace:
                    raise ValueError(
                        f"Video already exists with other content: {key}. "
                        "Replace it to import this version"
                    )
                try:
                    result = provider.transcribe(
                        file, language=language, word_timestamps=word_timestamps
                    )
                except Exception as exc:
                    raise RuntimeError(
                        f"Transcription failed for {source}: {exc}"
                    ) from exc
                document = VideoDocument(
                    video_id=key,
                    title=file.stem,
                    source=source,
                    language=result.language or language,
                    source_url=source_url,
                )
                segments = [
                    TranscriptSegment(
                        video_id=document.video_id,
                        segment_id=i,
                        start_time=s.start_time,
                        end_time=s.end_time,
                        text=s.text,
                        language=document.language,
                    )
                    for i, s in enumerate(result.segments, 1)
                ]
                words = {
                    i: s.words
                    for i, s in enumerate(result.segments, 1)
                    if word_timestamps and s.words
                }
                self._save(
                    document,
                    segments,
                    content_hash,
                    words,
                    replace=replace,
                    speech=details,
                )
                imported.append(document)
            except Exception as exc:
                if not directory:
                    raise
                failed[source] = str(exc)
        return IngestReport(imported=imported, skipped=skipped, failed=failed)

    def sync(self) -> list[str]:
        """Embed every video that the current model and vector store do not hold yet.

        Call it after adding or changing the embedder or store, or after a failed
        upload. Returns the IDs of the videos it indexed.
        """
        if self._embedder is None:
            raise ValueError("sync needs an embedder")
        return [v.video_id for v in self.videos() if self._index(v.video_id)]

    def delete_video(self, video_id: str) -> bool:
        """Remove a video from the database and its vector store."""
        if not self.get_video(video_id):
            return False
        self._unindex(video_id)
        self._store.delete(video_id)
        return True

    def videos(self) -> list[VideoDocument]:
        return self._store.videos(self._authorized)

    list_videos = videos

    def get_video(self, video_id: str) -> VideoDocument | None:
        return self._store.get_video(video_id) if self._scope([video_id]) else None

    def get_transcript(self, video_id: str) -> list[TranscriptSegment]:
        """Read the original timed cues in chronological order without reprocessing.

        Returns an empty list for silent, unknown or out-of-scope recordings.
        """
        if not self._scope([video_id]):
            return []
        return self._store.segments(video_id)

    def get_chunks(self, video_id: str) -> list[Chunk]:
        """Return the video's passages with their metadata, in order."""
        return self._store.chunks(video_id) if self._scope([video_id]) else []

    def get_words(self, video_id: str, segment_id: int) -> list[WordTimestamp]:
        """Return ordered word timings, or an empty list if unavailable."""
        return (
            self._store.get_words(video_id, segment_id)
            if self._scope([video_id])
            else []
        )

    def search(
        self,
        query: str,
        top_k: int | None = None,
        *,
        video_ids: Sequence[str] | None = None,
        min_similarity: float | None = None,
        mode: Mode | None = None,
        explain: bool = False,
        language: str | None = None,
        speaker: str | None = None,
    ) -> list[SearchResult] | ExplainedResults:
        started = perf_counter()
        cfg = self._config.query
        k = cfg.top_k if top_k is None else top_k
        if type(k) is not int or k < 1:
            raise ValueError("top_k must be a positive integer")
        if not isinstance(query, str):
            raise ValueError("query must be a string")
        opts = QuerySettings.model_validate(
            cfg.model_dump()
            | {
                "mode": mode if mode is not None else cfg.mode,
                "top_k": k,
                "min_similarity": cfg.min_similarity
                if min_similarity is None
                else min_similarity,
            }
        )
        algorithm = opts.mode
        if algorithm == "auto":
            algorithm = "hybrid" if self._embedder else "bm25"
        if self._retriever is not None:
            algorithm = "custom"
        vector = algorithm in ("semantic", "hybrid")
        if vector and self._embedder is None:
            raise ValueError("Semantic or hybrid search needs an embedder")
        ids = self._scope(video_ids)
        if language is not None or speaker is not None:
            ids = [
                r[0]
                for r in self._store.db.execute(
                    """SELECT video_id FROM videos WHERE
            (? IS NULL OR language=?) AND (? IS NULL OR EXISTS
            (SELECT 1 FROM segments s WHERE s.video_id=videos.video_id AND speaker=?))""",
                    (language, language, speaker, speaker),
                )
                if ids is None or r[0] in ids
            ]
        terms = set(words(query) if algorithm == "keyword" else content_words(query))
        trace = {} if explain else None
        count = max(k, opts.rerank_limit) if self._reranker else k
        target = None
        cache = "disabled"
        hits = []
        if terms and ids != []:
            if vector:
                e = self._config.embedding
                model = signature(self._embedder, e)
                if self._store.has_other_model(self._vectors.name, model):
                    raise ValueError(
                        "Some videos use another model, store or partial index. Call sync()"
                    )
                key = (model, query)
                if cfg.cache_size and key in self._cache:
                    cache = "hit"
                    target = self._cache.pop(key)
                else:
                    if cfg.cache_size:
                        cache = "miss"
                    target = self._embedder.embed_query(query)
                target = checked(
                    target,
                    dimension_for(self._store, model) or e.dimensions,
                    e.normalize,
                )
                if cfg.cache_size:
                    self._cache[key] = target
                    if len(self._cache) > cfg.cache_size:
                        self._cache.popitem(last=False)
            if self._retriever is not None:
                hits = list(self._retriever.search(query, count, video_ids=ids))[:count]
                if any(
                    h.video_id != h.chunk.video_id
                    or (ids is not None and h.video_id not in ids)
                    for h in hits
                ):
                    raise ValueError("Retriever returned out-of-scope content")
            else:
                hits = search(
                    self._store,
                    query,
                    count,
                    embedder=self._embedder if vector else None,
                    vectors=self._vectors if vector else None,
                    video_ids=ids,
                    min_similarity=opts.min_similarity,
                    settings=opts,
                    target=target,
                    expected_key=embedding_key(model, len(target))
                    if vector and not isinstance(self._vectors, LocalStore)
                    else None,
                    trace=trace,
                )
        if trace is not None:
            for h in hits:
                trace.setdefault(
                    h.chunk.chunk_id, Candidate(chunk_id=h.chunk.chunk_id)
                ).score = h.score
        if hits and self._reranker:
            scored = list(
                zip(
                    hits,
                    self._reranker.score(query, [h.chunk.text for h in hits]),
                    strict=True,
                )
            )
            if not all(math.isfinite(s) for h, s in scored):
                raise ValueError("Reranker must return finite scores")
            hits = []
            for h, s in sorted(scored, key=lambda pair: -pair[1]):
                if trace is not None:
                    trace[h.chunk.chunk_id].rerank = s
                hits.append(h.model_copy(update={"rerank_score": float(s)}))
        hits = hits[:k]
        if not explain:
            return hits
        return ExplainedResults(
            hits,
            Diagnostics(
                algorithm=algorithm,
                config=self.get_config() | {"query": opts.model_dump()},
                backend=self.get_capabilities()["vector_backend"],
                model=self._embedder.name if vector else None,
                dimensions=len(target) if target else None,
                filters={
                    "videos": len(ids) if ids is not None else None,
                    "language": language is not None,
                    "speaker": speaker is not None,
                },
                preprocessing="raw"
                if algorithm in ("semantic", "custom")
                else "NFC casefold"
                if algorithm == "keyword"
                else "NFC casefold, English stopwords, FTS5 porter",
                term_count=len(terms),
                candidates=list(trace.values()),
                selected=[h.citation for h in hits],
                cache=cache,
                latency_ms=1000 * (perf_counter() - started),
            ),
        )

    def _scope(self, video_ids):
        ids = _ids(video_ids)
        if self._authorized is None:
            return ids
        return [v for v in self._authorized if ids is None or v in ids]

    def ask(
        self,
        question: str,
        *,
        session_id: str | None = None,
        video_ids: Sequence[str] | None = None,
    ) -> Answer:
        return answer(
            self,
            question,
            session_id,
            self._scope(video_ids),
            self._config.answers,
            self._answer_provider,
            self._memory,
        )

    def reindex(
        self, progress: Callable[[str, int, int], None] | None = None
    ) -> list[str]:
        """Atomically rebuild local passages and both vector levels from stored cues."""
        videos = self.videos()
        if (
            self._vectors is not None and not isinstance(self._vectors, LocalStore)
        ) or any(
            self._store.indexed_in(v.video_id)[0] not in (None, "local") for v in videos
        ):
            raise ValueError(
                "Atomic reindex requires local SQLite. Use a new external collection and database for migration"
            )
        with self._store.atomic():
            for i, v in enumerate(videos, 1):
                meta = self._store.metadata(v.video_id)
                self._store.rebuild(
                    v.video_id, self._chunks(v, self._store.segments(v.video_id))
                )
                self._store.metadata(
                    v.video_id, self._metadata() | {"speech": meta.get("speech")}
                )
                self._index(v.video_id)
                if progress:
                    progress(v.video_id, i, len(videos))
        return [v.video_id for v in videos]

    def _save(
        self,
        document: VideoDocument,
        segments: list[TranscriptSegment],
        content_hash: str,
        words: dict[int, tuple[WordTimestamp, ...]] | None = None,
        *,
        replace: bool,
        speech: dict | None = None,
    ) -> None:
        if replace and not self._scope([document.video_id]):
            raise ValueError("Cannot replace out-of-scope video")
        chunks = self._chunks(document, segments)
        local = self._vectors is None or isinstance(self._vectors, LocalStore)
        with self._store.atomic() if local else nullcontext():
            if replace:
                self._unindex(document.video_id)
            self._store.add(
                document,
                segments,
                chunks,
                words,
                content_hash=content_hash,
                replace=replace,
                metadata=self._metadata() | {"speech": speech},
            )
            self._index(document.video_id)

    def _index(self, video_id: str) -> bool:
        if self._vectors is None or self._embedder is None:
            return False
        meta = self._store.metadata(video_id)
        if meta.get("semantic_model") and meta["semantic_model"] != signature(
            self._embedder, self._config.embedding
        ):
            raise ValueError(
                "Semantic boundaries depend on the old model. Call reindex()"
            )
        with (
            self._store.atomic()
            if isinstance(self._vectors, LocalStore)
            else nullcontext()
        ):
            return index_video(
                self._store,
                video_id,
                self._vectors,
                self._embedder,
                self._config.embedding,
            )

    def _unindex(self, video_id: str) -> None:
        """Remove a video's passages from its vector store before they change."""
        name, _ = self._store.indexed_in(video_id)
        if name is None or name == LocalStore.name:
            return  # SQLite removes local vectors together with the video.
        if self._vectors is None or self._vectors.name != name:
            raise ValueError(
                f"{video_id} is indexed in {name}. Open the database with that store"
            )
        self._vectors.delete([c.chunk_id for c in self._store.chunks(video_id)])
        self._store.set_indexed(video_id, None, None)

    def close(self) -> None:
        self._cache.clear()
        self._store.close()
        if (
            self._owns_embedder
            and isinstance(self._embedder, OpenAIEmbedder)
            and "_engine" in vars(self._embedder)
        ):
            self._embedder._engine.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()


def _ids(values: Sequence[str] | None) -> list[str] | None:
    if values is None:
        return None
    if isinstance(values, str) or any(
        not isinstance(v, str) or not v.strip() for v in values
    ):
        raise ValueError("Provide a sequence of nonblank video IDs")
    return list(dict.fromkeys(values))


def _file_hash(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()
