# Embedding providers

`Settings(embedding=EmbeddingSettings(provider="local", batch_size=8, revision="release-1"))` selects FastEmbedder. `VideoFAQ(..., embedder=custom)` takes priority. Lazy CPU loading is the default. eager=True loads FastEmbed before database open. CUDA requires an appropriate installed runtime. OpenAIEmbedder uses the hosted method for both documents and queries and optionally requests reduced dimensions. Client auth stays outside Settings.

Use the same artifact and preprocessing for line windows, passages and queries. Assign a stable name and a changed revision to identify a new artifact. The application checks declared and observed dimensions and rejects empty, zero and nonfinite data. Normalize toggles preprocessing. SQLite and cosine backends still compare directions. A normalized provider may already produce unit vectors.

`sync()` avoids redundant completed writes by model and destination. `QuerySettings(cache_size=32)` caches vectors in memory by signature and exact query, evicting the oldest unused entry. It holds user text in process until eviction or close. Results and authorizations are never cached. A model-backed boundary change requires reindex. `tests/test_configuration.py` and `tests/test_platform.py` exercise mismatch and failure. See [model evidence](03-retrieval-and-embeddings.md).
