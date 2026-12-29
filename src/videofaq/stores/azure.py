from collections.abc import Sequence
from datetime import UTC, datetime

from ..models import Chunk
from .base import batches

_VECTOR = "embedding"


class AzureAISearchStore:
    """Store passages in an Azure AI Search index, created on first use.

    `credential` is an AzureKeyCredential or a token credential. New documents can
    take a few seconds to appear in search results.
    """

    def __init__(self, endpoint: str, credential, index: str = "videofaq", **options):
        try:
            from azure.search.documents import SearchClient
            from azure.search.documents.indexes import SearchIndexClient
        except ImportError as exc:
            raise RuntimeError("Install videofaq[azure] for Azure AI Search") from exc
        self.index = index
        self.name = f"azure-ai-search:{endpoint.rstrip('/')}/{index}"
        self._indexes = SearchIndexClient(endpoint, credential, **options)
        self._documents = SearchClient(endpoint, index, credential, **options)
        self._ready = False

    def upsert(
        self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]
    ) -> None:
        documents = [
            _document(chunk) | {_VECTOR: list(map(float, vector))}
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        if not documents:
            return
        if not self._exists():
            self._indexes.create_index(_schema(self.index, len(vectors[0])))
            self._ready = True
        # Azure accepts 1,000 documents or 16 MB per request.
        for batch in batches(documents, 200):
            _check(self._documents.upload_documents(list(batch)))

    def search(
        self, vector: Sequence[float], limit: int, video_ids: Sequence[str] | None
    ) -> list[tuple[Chunk, float]]:
        from azure.search.documents.models import VectorizedQuery

        if (video_ids is not None and not video_ids) or not self._exists():
            return []
        only = None
        if video_ids is not None:
            only = " or ".join(
                "video_id eq '" + video_id.replace("'", "''") + "'"
                for video_id in video_ids
            )
        query = VectorizedQuery(
            vector=list(map(float, vector)), k_nearest_neighbors=limit, fields=_VECTOR
        )
        found = self._documents.search(
            search_text=None, vector_queries=[query], filter=only, top=limit
        )
        # Azure reports 1 / (1 + cosine distance).
        return [(_chunk(d), 2 - 1 / d["@search.score"]) for d in found]

    def delete(self, chunk_ids: Sequence[str]) -> None:
        if chunk_ids and self._exists():
            for batch in batches(chunk_ids, 1000):
                _check(
                    self._documents.delete_documents([{"chunk_id": i} for i in batch])
                )

    def close(self) -> None:
        self._documents.close()
        self._indexes.close()

    def _exists(self) -> bool:
        if not self._ready:
            self._ready = self.index in self._indexes.list_index_names()
        return self._ready


def _check(results) -> None:
    failed = [r for r in results if not r.succeeded]
    if failed:
        raise RuntimeError(
            f"Azure AI Search rejected {len(failed)} documents: {failed[0].error_message}"
        )


def _document(chunk: Chunk) -> dict:
    return chunk.model_dump(mode="json") | {
        "deep_link": chunk.deep_link,
        "indexed_at": datetime.now(UTC).isoformat(),
    }


def _chunk(document: dict) -> Chunk:
    return Chunk(**{k: v for k, v in document.items() if k in Chunk.model_fields})


def _schema(name: str, dimensions: int):
    from azure.search.documents.indexes.models import (
        HnswAlgorithmConfiguration,
        SearchableField,
        SearchField,
        SearchFieldDataType,
        SearchIndex,
        SemanticConfiguration,
        SemanticField,
        SemanticPrioritizedFields,
        SemanticSearch,
        SimpleField,
        VectorSearch,
        VectorSearchProfile,
    )

    kind = SearchFieldDataType
    return SearchIndex(
        name=name,
        fields=[
            SimpleField(name="chunk_id", type=kind.String, key=True),
            SimpleField(name="embedding_key", type=kind.String),
            SimpleField(
                name="video_id", type=kind.String, filterable=True, facetable=True
            ),
            SearchableField(name="title", analyzer_name="en.microsoft"),
            SearchableField(name="text", analyzer_name="en.microsoft"),
            SearchableField(
                name="keywords", collection=True, filterable=True, facetable=True
            ),
            SimpleField(
                name="speakers",
                type=kind.Collection(kind.String),
                filterable=True,
                facetable=True,
            ),
            SimpleField(name="language", type=kind.String, filterable=True),
            SimpleField(name="source", type=kind.String, filterable=True),
            SimpleField(name="source_url", type=kind.String),
            SimpleField(name="deep_link", type=kind.String),
            SimpleField(name="position", type=kind.Int32, sortable=True),
            SimpleField(
                name="start_time", type=kind.Double, filterable=True, sortable=True
            ),
            SimpleField(
                name="end_time", type=kind.Double, filterable=True, sortable=True
            ),
            SimpleField(name="segment_ids", type=kind.Collection(kind.Int32)),
            SimpleField(name="indexed_at", type=kind.DateTimeOffset, filterable=True),
            SearchField(
                name=_VECTOR,
                type=kind.Collection(kind.Single),
                searchable=True,
                hidden=True,
                vector_search_dimensions=dimensions,
                vector_search_profile_name="cosine",
            ),
        ],
        vector_search=VectorSearch(
            algorithms=[HnswAlgorithmConfiguration(name="hnsw")],
            profiles=[
                VectorSearchProfile(name="cosine", algorithm_configuration_name="hnsw")
            ],
        ),
        semantic_search=SemanticSearch(
            configurations=[
                SemanticConfiguration(
                    name="passages",
                    prioritized_fields=SemanticPrioritizedFields(
                        title_field=SemanticField(field_name="title"),
                        content_fields=[SemanticField(field_name="text")],
                        keywords_fields=[SemanticField(field_name="keywords")],
                    ),
                )
            ]
        ),
    )
