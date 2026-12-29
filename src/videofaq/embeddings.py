"""Optional text embeddings. Any object with these three members can be used instead."""

from collections.abc import Sequence
from functools import cached_property
from typing import Protocol


class Embedder(Protocol):
    name: str
    """Identifies the model. Changing it makes `VideoFAQ.sync` embed videos again."""

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class FastEmbedder:
    """Local ONNX model on the CPU. The first use downloads its weights."""

    def __init__(
        self,
        model: str = "BAAI/bge-small-en-v1.5",
        *,
        batch_size: int = 16,
        device: str = "cpu",
        revision: str = "unversioned",
    ):
        if (
            not model.strip()
            or device not in ("cpu", "cuda")
            or batch_size < 1
            or not revision.strip()
        ):
            raise ValueError(
                "Choose a nonblank model and revision, cpu or cuda, and a positive batch size"
            )
        self.batch_size, self.device, self.revision = batch_size, device, revision
        self.model = model
        self.name = f"fastembed:{model}"

    @cached_property
    def _engine(self):
        try:
            from fastembed import TextEmbedding
        except ImportError as exc:
            raise RuntimeError("Install videofaq[embeddings] for FastEmbed") from exc
        if self.device == "cuda":
            from onnxruntime import get_available_providers

            if "CUDAExecutionProvider" not in get_available_providers():
                raise ValueError(
                    "CUDA unavailable. Use device='cpu' or install ONNX Runtime GPU"
                )
        return TextEmbedding(
            self.model,
            providers=[
                "CUDAExecutionProvider"
                if self.device == "cuda"
                else "CPUExecutionProvider"
            ],
        )

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        # Small batches keep memory low on an 8 GB machine.
        return [
            v.tolist()
            for v in self._engine.embed(list(texts), batch_size=self.batch_size)
        ]

    def embed_query(self, text: str) -> list[float]:
        return next(iter(self._engine.query_embed(text))).tolist()


class OpenAIEmbedder:
    """Hosted embeddings. The client owns authentication and transport."""

    def __init__(
        self,
        model: str = "text-embedding-3-small",
        *,
        client=None,
        revision: str = "unversioned",
        dimensions: int | None = None,
    ):
        self.name = f"openai:{model}"
        self.model, self.revision, self.dimensions, self.client = (
            model,
            revision,
            dimensions,
            client,
        )

    @cached_property
    def _engine(self):
        if self.client is not None:
            return self.client
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError(
                "Install videofaq[openai] for hosted embeddings"
            ) from exc
        return OpenAI()

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        options = {"dimensions": self.dimensions} if self.dimensions else {}
        data = self._engine.embeddings.create(
            model=self.model, input=list(texts), **options
        ).data
        return [r.embedding for r in sorted(data, key=lambda r: r.index)]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]
