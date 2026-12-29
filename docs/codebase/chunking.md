# Timed passages

[src/videofaq/chunking.py](../../src/videofaq/chunking.py)

ChunkSettings checks duration and word constraints. Chunker groups IDs only. build_chunks sorts original cues and optionally detects semantic boundaries by adjacent cosine. _group accumulates new cues and _tail carries bounded overlap. _keywords rewards frequent, distinctive terms and bigrams from _candidates. _chunk_id hashes video and position. A single long cue remains whole.

**Example**  three launch cues → one 2–24 s passage

**Imports**  .embeddings, .models, .text, collections, collections.abc, hashlib, math, pydantic, re, typing. See the [import legend](index.md) for their roles.

**Imported by**  api, config, __init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[ChunkSettings L19](../../src/videofaq/chunking.py#L19) | `strategy: Literal['temporal', 'token', 'speaker', 'semantic'], context_window: int, max_tokens: int, min_words: int, semantic_threshold: float, max_seconds: float, min_seconds: float, overlap_seconds: float, pause_seconds: float, max_words: int` | `BaseModel` | `—`
[ChunkSettings.check_limits L35](../../src/videofaq/chunking.py#L35) | `self` | `inferred` | `@model_validator(mode='after'), model_validator, ValueError, max`
[Chunker L45](../../src/videofaq/chunking.py#L45) | `name: str` | `Protocol` | `—`
[Chunker.group L48](../../src/videofaq/chunking.py#L48) | `self, segments: Sequence[TranscriptSegment], settings: ChunkSettings` | `Sequence[Sequence[int]]` | `—`
[build_chunks L53](../../src/videofaq/chunking.py#L53) | `document: VideoDocument, segments: Sequence[TranscriptSegment], settings: ChunkSettings \| None=None, *, chunker: Chunker \| None=None, embedder: Embedder \| None=None, token_count: Callable[[str], int] \| None=None` | `list[Chunk]` | `sorted, _keywords, ChunkSettings, set, _group, Chunk, list, any, ValueError, embedder.embed_documents`
[_chunk_id L111](../../src/videofaq/chunking.py#L111) | `video_id: str, position: int` | `str` | `hashlib.sha256, f'{video_id}\x00{position}'.encode`
[_group L116](../../src/videofaq/chunking.py#L116) | `segments: Sequence[TranscriptSegment], limits: ChunkSettings, breaks: set[int], token_count: Callable[[str], int] \| None` | `list[list[TranscriptSegment]]` | `current.append, groups.append, sum, _tail, len, count, current.pop, words, ' '.join, s.text.split`
[_tail L164](../../src/videofaq/chunking.py#L164) | `group: list[TranscriptSegment], following: TranscriptSegment, limits: ChunkSettings` | `list[TranscriptSegment]` | `len, reversed, following.text.split, tail.insert, segment.text.split`
[_keywords L181](../../src/videofaq/chunking.py#L181) | `passages: list[list[str]]` | `list[tuple[str, ...]]` | `Counter, sorted, chosen.append, _candidates, tuple, any, terms.append, len, set, math.log`
[_candidates L206](../../src/videofaq/chunking.py#L206) | `texts: list[str]` | `inferred` | `re.split, words, zip, len, w.isdigit`

## Independent check

Run `python -m pytest tests/test_search.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Sorting costs O(n log n). Recounting a growing group can become quadratic and semantic grouping currently materializes cue vectors. An incremental token counter needs tokenizer boundary tests.

**Interview prompt**  Why is a stable passage ID insufficient for cache invalidation?
