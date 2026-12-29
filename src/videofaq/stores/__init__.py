"""Vector stores that hold passages, their metadata and their embeddings."""

from .azure import AzureAISearchStore
from .base import VectorStore
from .chroma import ChromaStore
from .local import LocalStore
from .pgvector import PgVectorStore
from .qdrant import QdrantStore

__all__ = [
    "AzureAISearchStore",
    "ChromaStore",
    "LocalStore",
    "PgVectorStore",
    "QdrantStore",
    "VectorStore",
]
