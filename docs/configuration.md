# Configuring a collection

`VideoFAQ()` opens video.db, uses BM25 and keeps model dependencies unloaded. `VideoFAQ(":memory:", retrieval_mode="keyword")` runs the older cue algorithm. For explicit configuration use `Settings`. No implicit environment or file reads for ordinary construction. The package never reads .env by itself.

```python
from videofaq import Settings, QuerySettings, ChunkSettings, VideoFAQ

settings = Settings(
    query=QuerySettings(top_k=3, candidates=25),
    chunking=ChunkSettings(max_words=100, context_window=0),
)
with VideoFAQ(":memory:", config=settings) as app:
    print(app.validate_config(), app.get_capabilities(), app.get_config())
    print(app.get_index_info(), app.plan_reindex())
```

Lowest to highest precedence is model defaults, YAML via Settings.load, environment keys such as VIDEOFAQ_QUERY__TOP_K, explicit section overrides to load, constructor overrides, then method parameters. Injected objects supply their own implementation and model identity. An injected retriever handles all modes. Whole ChunkSettings passed to the constructor replaces the section. `Settings.load` uses optional PyYAML safe_load, rejects unexpected fields and validates finite numbers. Configuration should contain no credentials. Use trusted objects for clients. Never log entire index metadata or provider exceptions.

Section | Constructor and path | When it matters | Independent check
---|---|---|---
speech | config.SpeechSettings → api._speech_provider → media.FasterWhisper or OpenAIWhisper.transcribe | model, device, compute_type, batch_size, language, word_timestamps. CPU int8 and batch 1 default. Batched Faster-Whisper needs more RAM. Standard Whisper rejects custom batch/compute settings. | pytest tests/test_media.py
chunking | ChunkSettings → api._chunks → chunking.build_chunks | boundary, token, pause, speaker and semantic limits affect indexing. Rebuild after changes. | pytest tests/test_search.py tests/test_platform.py -k "passage or strategies"
embedding | EmbeddingSettings → api constructor → indexing.index_video and embed_query | provider local/openai or injected, model, revision, device, dimensions, batch_size, normalize, eager. Increasing batch size trades memory for throughput. | pytest tests/test_configuration.py
vector_backend | sqlite or faiss → LocalStore or FaissStore. Inject store for remote SDK. | Local methods share durable blobs. External copy needs sync. | pytest tests/test_stores.py
query | QuerySettings → api.search → search.search | mode, top_k, candidates, lexical_weight, dense_weight, min_similarity, rerank_limit and cache_size. No rewriting data. | pytest tests/test_extensions.py
answers | AnswerSettings → answers.answer → optional selector.select | temperature, max_tokens, retries, timeout, max_calls, max_cost, prompt, prompt_version, history_size. No index change. | pytest tests/test_platform.py -k "budget or memory"

`get_config` omits the prompt and never serializes provider clients. It describes the configured defaults, while per-call overrides appear in explain or persisted speech metadata. `get_capabilities` describes configured paths, not installed SDK health. `get_index_info` describes stored settings. Supplied names, model paths, video IDs and revision strings must be safe identifiers.

See [worked configurations](configuration-examples.md), [provider protocols](provider-interfaces.md) and [migration](index-migration.md).
