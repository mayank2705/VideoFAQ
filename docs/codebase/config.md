# Configuration policy

[src/videofaq/config.py](../../src/videofaq/config.py)

Options forbids extra keys, mutable settings and nonfinite numbers. SpeechSettings and EmbeddingSettings reject incompatible provider options. QuerySettings holds online retrieval limits. AnswerSettings bounds optional selection. Settings.load merges safe YAML, environment fields and explicit overrides, then validates. Constructor overrides are resolved later in api.py.

**Example**  Settings.load(query={'top_k':2}) → validated settings

**Imports**  .chunking, os, pathlib, pydantic, typing, yaml. See the [import legend](index.md) for their roles.

**Imported by**  answers, api, indexing, search, selector, __init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[Options L14](../../src/videofaq/config.py#L14) | `—` | `BaseModel` | `—`
[QuerySettings L24](../../src/videofaq/config.py#L24) | `mode: Mode, top_k: int, candidates: int \| None, lexical_weight: float, dense_weight: float, min_similarity: float, rerank_limit: int, cache_size: int` | `Options` | `—`
[SpeechSettings L35](../../src/videofaq/config.py#L35) | `provider: Literal['faster-whisper', 'whisper'], model: str, device: Literal['cpu', 'cuda'], compute_type: str \| None, batch_size: int, language: str \| None, word_timestamps: bool` | `Options` | `—`
[SpeechSettings.supported L45](../../src/videofaq/config.py#L45) | `self` | `Self` | `@model_validator(mode='after'), model_validator, ValueError, self.model.endswith`
[EmbeddingSettings L57](../../src/videofaq/config.py#L57) | `provider: Literal['local', 'openai'] \| None, model: str \| None, revision: str, batch_size: int, dimensions: int \| None, normalize: bool, device: Literal['cpu', 'cuda'], eager: bool` | `Options` | `—`
[EmbeddingSettings.supported L68](../../src/videofaq/config.py#L68) | `self` | `Self` | `@model_validator(mode='after'), model_validator, ValueError`
[AnswerSettings L74](../../src/videofaq/config.py#L74) | `max_calls: int, retries: int, max_tokens: int, max_cost: float, timeout: float, temperature: float, prompt: str, prompt_version: str, history_size: int` | `Options` | `—`
[Settings L89](../../src/videofaq/config.py#L89) | `vector_backend: Literal['sqlite', 'faiss'], chunking: ChunkSettings, speech: SpeechSettings, embedding: EmbeddingSettings, query: QuerySettings, answers: AnswerSettings` | `Options` | `—`
[Settings.load L98](../../src/videofaq/config.py#L98) | `cls, path: str \| Path \| None=None, **overrides` | `Self` | `@classmethod, os.environ.items, overrides.items, cls.model_validate, yaml.safe_load, Path(path).read_text, isinstance, ValueError, key.startswith, key[9:].lower().split, RuntimeError`

## Independent check

Run `python -m pytest tests/test_configuration.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Loading is linear in the file and environment sizes. Implicit environment loading could change default offline behavior unexpectedly.

**Interview prompt**  Which changes require a new vector index?
