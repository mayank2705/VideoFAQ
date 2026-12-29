# Provider contracts

Protocols use structural typing. Implement the methods, with no need to subclass. VideoFAQ.validate_config checks callable members before connecting. Behavioral contracts still need tests.

Role | Required members | Boundary and obligations
---|---|---
media.Transcriber | transcribe(path, *, language, word_timestamps) → Transcription | Return ordered SpeechSegments in seconds, optional WordTimestamp tuples. Explicit call parameter overrides injected default.
chunking.Chunker | name and group(segments, settings) → groups of integer IDs | Cover all original cues. Keep each group in chronological order. Core reconstructs timestamps.
embeddings.Embedder | name, embed_documents(texts), embed_query(text) | One finite nonzero vector per text, consistent dimension, same meaning across calls. Set revision when weights change.
stores.base.VectorStore | name, upsert(chunks, vectors), search(vector, limit, video_ids), delete(chunk_ids) | Preserve full Chunk including embedding_key. Cosine descending. None allows all. Empty scope returns none. Filter before top-k. Deletion repeatable.
retrieval.Retriever | search(query, top_k, *, video_ids) → sequence of SearchResult | Own ranking and apply filters at the source. Return matching chunk and video. The facade rejects out-of-scope IDs.
retrieval.Reranker | score(query, passages) → one finite float per passage | Larger wins. Values are independent from baseline score. No edits to content.
answers.AnswerProvider | estimate(question, quotes, settings) → cost bound, select(question, quotes, settings, timeout) → Selection | Zero-based quote index or null, completion tokens and cost. Never run tools. Honor deadline, cost and token limits.
answers.Memory | history(key, limit) and append(key, question, limit) | Newest first, isolate keys, bound retention. SQLiteMemory is caller-owned.

Use one app per thread and close injected clients, memory stores and external connections yourself. The app closes its SQLite connection, clears query embeddings and closes its own hosted embedding client. SDK engines cached on surviving provider objects may retain RAM until released. See [custom examples](custom-providers.md).
