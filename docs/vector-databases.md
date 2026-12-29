# Where vectors live

SQLite is authoritative for cues, FTS5 and line vectors in all modes. Pass an embedder and omit store for LocalStore. For `vector_backend="faiss"`, FaissStore builds an exact Inner Product index on unit vectors from the same blobs. It caches one scoped matrix per connection, refreshing on SQLite changes. The RAM index rebuilds after restart. No separate FAISS file. External stores contain passage copies and metadata.

Adapter | Constructor input | Failure or cost
---|---|---
LocalStore | TranscriptStore, NumPy | sequential read every search, bounded blocks
FaissStore | TranscriptStore, faiss-cpu | full eligible matrix in RAM, repeated builds for changing filters
QdrantStore | QdrantClient, collection | UUID conversion, payload index on video ID, in-memory tests have no effective payload index
ChromaStore | client, collection | explicit embeddings, metadata JSON and cosine collection. Confirm configuration of preexisting collections.
PgVectorStore | psycopg connection, table | needs vector extension, table privileges and committed writes. Use autocommit or explicitly commit the outer transaction.
AzureAISearchStore | endpoint, credential, index | escaping and upload response checks, eventual visibility. Recreate legacy schemas without embedding_key under a fresh name.

`sync()` imports into the configured store. Collection identity is a caller contract. Use different names across deployments, models and tenants. Never embed credentials into a name or endpoint. Unscoped shared-store reads can return remote-only passages. Protect physical stores separately. Test using `python -m pytest tests/test_stores.py -rs`. See [migration](index-migration.md).
