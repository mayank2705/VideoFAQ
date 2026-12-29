# Speech conversion

[src/videofaq/media.py](../../src/videofaq/media.py)

media_files enumerates sorted, supported paths. Transcriber produces Transcription with SpeechSegment tuples. _word validates optional timings. FasterWhisper caches a VAD-enabled model, optionally batched. OpenAIWhisper loads a local model requiring FFmpeg and translates SDK dictionaries. Both translate time units into seconds and exclude zero-length words.

**Example**  fake speech → Payment failed, 2–4 seconds

**Imports**  .models, faster_whisper, functools, pathlib, pydantic, typing, whisper. See the [import legend](index.md) for their roles.

**Imported by**  api, cli, __init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[media_files L25](../../src/videofaq/media.py#L25) | `path: Path` | `list[Path]` | `path.is_file, sorted, path.exists, FileNotFoundError, ValueError, path.suffix.lower, path.rglob, p.as_posix, p.is_file, p.suffix.lower`
[SpeechSegment L45](../../src/videofaq/media.py#L45) | `text: str, words: tuple[WordTimestamp, ...]` | `_Interval` | `—`
[Transcription L50](../../src/videofaq/media.py#L50) | `language: str \| None, segments: tuple[SpeechSegment, ...]` | `BaseModel` | `—`
[Transcriber L55](../../src/videofaq/media.py#L55) | `—` | `Protocol` | `—`
[Transcriber.transcribe L56](../../src/videofaq/media.py#L56) | `self, path: Path, *, language: str \| None, word_timestamps: bool` | `Transcription` | `—`
[_word L61](../../src/videofaq/media.py#L61) | `word: str, start: float, end: float` | `WordTimestamp` | `WordTimestamp`
[FasterWhisper L65](../../src/videofaq/media.py#L65) | `—` | `—` | `—`
[FasterWhisper.__init__ L66](../../src/videofaq/media.py#L66) | `self, model: str='base.en', *, device: str='cpu', compute_type: str='int8', batch_size: int=1` | `None` | `—`
[FasterWhisper._engine L82](../../src/videofaq/media.py#L82) | `self` | `inferred` | `@cached_property, WhisperModel, BatchedInferencePipeline, RuntimeError`
[FasterWhisper.transcribe L98](../../src/videofaq/media.py#L98) | `self, path: Path, *, language: str \| None=None, word_timestamps: bool=False` | `Transcription` | `Transcription, engine.transcribe, str, ValueError, tuple, SpeechSegment, s.text.strip, _word`
[OpenAIWhisper L134](../../src/videofaq/media.py#L134) | `—` | `—` | `—`
[OpenAIWhisper.__init__ L137](../../src/videofaq/media.py#L137) | `self, model: str='base.en', *, device: str='cpu'` | `None` | `—`
[OpenAIWhisper._engine L142](../../src/videofaq/media.py#L142) | `self` | `inferred` | `@cached_property, whisper.load_model, RuntimeError`
[OpenAIWhisper.transcribe L149](../../src/videofaq/media.py#L149) | `self, path: Path, *, language: str \| None=None, word_timestamps: bool=False` | `Transcription` | `self._engine.transcribe, Transcription, str, tuple, SpeechSegment, s['text'].strip, _word, s.get`

## Independent check

Run `python -m pytest tests/test_media.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Memory scales with the recording plus model. A streaming adapter would need durable partial checkpoints. Exceptions are chained at the ingestion boundary.

**Interview prompt**  Where can a lazy segment iterator raise?
