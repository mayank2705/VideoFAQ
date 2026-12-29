# Choosing passage boundaries

`ChunkSettings` is frozen. `build_chunks` sorts by (time, id), groups whole cues, computes keywords and derives original time ranges. Hard limits apply before adding the next cue. A single oversized cue is never cut. Common defaults are 45 seconds, 200 words, pause threshold 2 seconds, minimum duration 20 seconds before a pause split and 10 seconds of overlap. min_words is a soft minimum at pauses. No overlap across boundaries or long pauses.

Strategy | Extra rule | Trade-off
---|---|---
temporal | duration, pauses and words | inexpensive, may combine topics
token | max_tokens counts Unicode words by default. Supply token_count(text) for the actual model tokenizer. | repeated tokenization costs CPU. Keep headroom for titles.
speaker | split at a change of voice label | VTT single-voice tags only. Missing labels do not infer speakers.
semantic | adjacent cue cosine below semantic_threshold starts a passage | requires an embedder, extra cue inference and memory for per-video boundary vectors. Evaluate noisy short speech.
custom | inject a named group strategy | owns all boundaries. Version its name when behavior changes.

context_window is the number of neighboring cues on each side for line vectors. It does not change the source interval. At 1, a two-cue video produces identical windows. Try zero for independent facts. Rebuild locally after changing settings. `tests/test_platform.py` covers speaker, semantic and token splits, rollback and word persistence. Use an independently labelled set to choose settings.
