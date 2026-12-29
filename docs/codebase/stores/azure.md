# Azure transport

[src/videofaq/stores/azure.py](../../../src/videofaq/stores/azure.py)

AzureAISearchStore creates document and schema clients. _exists discovers indexes, _schema declares fields and HNSW. _document serializes metadata. _check catches partial rejection. search escapes IDs and converts Azure scores into cosine. _chunk restores the payload. delete batches keys. close releases clients.

**Example**  score 0.5 → cosine 0

**Imports**  ..models, .base, azure.search.documents, azure.search.documents.indexes, azure.search.documents.indexes.models, azure.search.documents.models, collections.abc, datetime. See the [import legend](../index.md) for their roles.

**Imported by**  stores/__init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[AzureAISearchStore L10](../../../src/videofaq/stores/azure.py#L10) | `—` | `—` | `—`
[AzureAISearchStore.__init__ L17](../../../src/videofaq/stores/azure.py#L17) | `self, endpoint: str, credential, index: str='videofaq', **options` | `None` | `SearchIndexClient, SearchClient, RuntimeError, endpoint.rstrip`
[AzureAISearchStore.upsert L29](../../../src/videofaq/stores/azure.py#L29) | `self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]` | `None` | `batches, self._exists, self._indexes.create_index, _check, _document, zip, _schema, self._documents.upload_documents, list, len`
[AzureAISearchStore.search L45](../../../src/videofaq/stores/azure.py#L45) | `self, vector: Sequence[float], limit: int, video_ids: Sequence[str] \| None` | `list[tuple[Chunk, float]]` | `VectorizedQuery, self._documents.search, ' or '.join, self._exists, list, _chunk, map, video_id.replace`
[AzureAISearchStore.delete L67](../../../src/videofaq/stores/azure.py#L67) | `self, chunk_ids: Sequence[str]` | `None` | `self._exists, batches, _check, self._documents.delete_documents`
[AzureAISearchStore.close L74](../../../src/videofaq/stores/azure.py#L74) | `self` | `None` | `self._documents.close, self._indexes.close`
[AzureAISearchStore._exists L78](../../../src/videofaq/stores/azure.py#L78) | `self` | `bool` | `self._indexes.list_index_names`
[_check L84](../../../src/videofaq/stores/azure.py#L84) | `results` | `None` | `RuntimeError, len`
[_document L92](../../../src/videofaq/stores/azure.py#L92) | `chunk: Chunk` | `dict` | `chunk.model_dump, datetime.now(UTC).isoformat, datetime.now`
[_chunk L99](../../../src/videofaq/stores/azure.py#L99) | `document: dict` | `Chunk` | `Chunk, document.items`
[_schema L103](../../../src/videofaq/stores/azure.py#L103) | `name: str, dimensions: int` | `inferred` | `SearchIndex, VectorSearch, SemanticSearch, SimpleField, SearchableField, SearchField, kind.Collection, HnswAlgorithmConfiguration, VectorSearchProfile, SemanticConfiguration`

## Independent check

Run `python -m pytest tests/test_stores.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Network and eventual visibility dominate. The REST imitation cannot prove deployment compatibility. A dedicated new index avoids legacy schema drift.

**Interview prompt**  How can HTTP success hide per-document failures?
