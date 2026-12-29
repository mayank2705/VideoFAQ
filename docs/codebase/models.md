# Domain records

[src/videofaq/models.py](../../src/videofaq/models.py)

_Record enforces identifiers. _Interval rejects invalid timing. VideoDocument carries source metadata. WordTimestamp, VideoCitation and TranscriptSegment progressively describe a word or cue. Chunk describes context. SearchResult preserves the original moment and exposes citation and deep_link properties. IngestReport separates outcomes. deep_link replaces YouTube time arguments or media fragments.

**Example**  seconds 75.9 → YouTube t=75s

**Imports**  pydantic, urllib.parse. See the [import legend](index.md) for their roles.

**Imported by**  answers, api, chunking, media, retrieval, search, service, storage, subtitles, __init__, stores/azure, stores/base, stores/chroma, stores/faiss, stores/local, stores/pgvector, stores/qdrant.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[_Record L8](../../src/videofaq/models.py#L8) | `video_id: str` | `BaseModel` | `—`
[VideoDocument L15](../../src/videofaq/models.py#L15) | `title: str, source: str, language: str \| None, source_url: str \| None` | `_Record` | `—`
[_Interval L22](../../src/videofaq/models.py#L22) | `start_time: float, end_time: float` | `BaseModel` | `—`
[_Interval.check_interval L30](../../src/videofaq/models.py#L30) | `self` | `inferred` | `@model_validator(mode='after'), model_validator, ValueError`
[WordTimestamp L36](../../src/videofaq/models.py#L36) | `word: str` | `_Interval` | `—`
[VideoCitation L40](../../src/videofaq/models.py#L40) | `segment_id: int` | `_Interval, _Record` | `—`
[TranscriptSegment L44](../../src/videofaq/models.py#L44) | `text: str, language: str \| None, speaker: str \| None` | `VideoCitation` | `—`
[Chunk L50](../../src/videofaq/models.py#L50) | `chunk_id: str, embedding_key: str \| None, position: int, title: str, source: str, source_url: str \| None, language: str \| None, segment_ids: tuple[int, ...], speakers: tuple[str, ...], keywords: tuple[str, ...], text: str` | `_Interval, _Record` | `—`
[Chunk.deep_link L66](../../src/videofaq/models.py#L66) | `self` | `str \| None` | `@property, deep_link`
[SearchResult L70](../../src/videofaq/models.py#L70) | `score: float, similarity: float \| None, rerank_score: float \| None, chunk: Chunk` | `TranscriptSegment` | `—`
[SearchResult.citation L82](../../src/videofaq/models.py#L82) | `self` | `VideoCitation` | `@property, VideoCitation.model_validate, self.model_dump`
[SearchResult.deep_link L86](../../src/videofaq/models.py#L86) | `self` | `str \| None` | `@property, deep_link`
[IngestReport L90](../../src/videofaq/models.py#L90) | `imported: tuple[VideoDocument, ...], skipped: tuple[str, ...], failed: dict[str, str]` | `BaseModel` | `—`
[deep_link L99](../../src/videofaq/models.py#L99) | `url: str \| None, seconds: float` | `str \| None` | `urlsplit, urlunsplit, query.append, parts._replace, (parts.hostname or '').removeprefix, parse_qsl, urlencode, int`

## Independent check

Run `python -m pytest tests/test_videofaq.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Schema changes affect SQL, public callers and remote JSON. Validation costs scale with input fields. Dataclasses would need manual boundary validation.

**Interview prompt**  Why store seconds rather than formatted display strings?
