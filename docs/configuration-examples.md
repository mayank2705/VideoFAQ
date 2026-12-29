# Running configurations

From an installed checkout, save this as settings.yml and install `.[config]`.

```yaml
query:
  mode: bm25
  candidates: 30
  top_k: 5
chunking:
  strategy: token
  max_tokens: 128
  context_window: 0
speech:
  model: base
  language: hi
  word_timestamps: true
```

```powershell
$env:VIDEOFAQ_QUERY__TOP_K = "2"
python -c "from videofaq import Settings; print(Settings.load('settings.yml', query={'candidates':40}).query)"
Remove-Item Env:VIDEOFAQ_QUERY__TOP_K
python examples/configurations.py
python examples/configurations.py --backend custom
python examples/configurations.py --backend faiss
python examples/configurations.py --backend qdrant
```

The example uses launch.srt in temporary collections. Default and custom need only the core package. FAISS needs `.[faiss,embeddings]`, Qdrant needs `.[qdrant,embeddings]` and uses an in-process client. Both were run with BGE. For an optional multilingual experiment the FastEmbed 0.10 registry lists `python examples/configurations.py --backend faiss --model sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. Check disk and RAM first. This variant was not downloaded or evaluated.

`python examples/configurations.py --backend openai` requires `.[openai]` and OPENAI_API_KEY. It sends synthetic text and incurs costs. Only use it with explicit authorization. Tests use a fake client.

To compose options in Python use `VideoFAQ("sample.db", embedding_provider="local", retrieval_mode="hybrid", vector_backend="faiss", chunking=ChunkSettings(context_window=0))`. Index first, then query. The CLI flag --semantic retains the existing hybrid behavior. `search --mode semantic` selects only dense candidates.
