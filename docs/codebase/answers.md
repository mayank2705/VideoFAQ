# Evidence and history

[src/videofaq/answers.py](../../src/videofaq/answers.py)

Answer is an immutable result. Selection bounds the provider output. AnswerProvider and Memory are structural contracts. SQLiteMemory creates an indexed table of prior questions, reads newest first and prunes on append. answer hashes collection, version, scope and session to partition history. It expands a pronoun with one prior question, reads original segments, checks overlap and deduplicates citations. The selector can choose an index or abstain. A failed selector falls back to a quote. Cost bounds are reservations.

**Example**  refund deadline → Insufficient evidence.

**Imports**  .api, .config, .models, .text, __future__, hashlib, json, pathlib, pydantic, sqlite3, time, typing. See the [import legend](index.md) for their roles.

**Imported by**  api, selector, service, workflow, __init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[Answer L22](../../src/videofaq/answers.py#L22) | `answer: str, citations: tuple[VideoCitation, ...], llm_calls: int, tokens: int, cost: float, status: str, prompt_version: str` | `BaseModel` | `—`
[Selection L33](../../src/videofaq/answers.py#L33) | `index: int \| None, tokens: int, cost: float` | `BaseModel` | `—`
[AnswerProvider L40](../../src/videofaq/answers.py#L40) | `—` | `Protocol` | `—`
[AnswerProvider.estimate L41](../../src/videofaq/answers.py#L41) | `self, question: str, quotes: list[str], settings: AnswerSettings` | `float` | `—`
[AnswerProvider.select L44](../../src/videofaq/answers.py#L44) | `self, question: str, quotes: list[str], settings: AnswerSettings, timeout: float` | `Selection` | `—`
[Memory L49](../../src/videofaq/answers.py#L49) | `—` | `Protocol` | `—`
[Memory.history L50](../../src/videofaq/answers.py#L50) | `self, key: str, limit: int` | `list[str]` | `—`
[Memory.append L51](../../src/videofaq/answers.py#L51) | `self, key: str, question: str, limit: int` | `None` | `—`
[SQLiteMemory L54](../../src/videofaq/answers.py#L54) | `—` | `—` | `—`
[SQLiteMemory.__init__ L57](../../src/videofaq/answers.py#L57) | `self, path: str \| Path` | `None` | `sqlite3.connect, self.db.execute`
[SQLiteMemory.history L64](../../src/videofaq/answers.py#L64) | `self, key: str, limit: int` | `list[str]` | `self.db.execute`
[SQLiteMemory.append L73](../../src/videofaq/answers.py#L73) | `self, key: str, question: str, limit: int` | `None` | `self.db.execute`
[SQLiteMemory.close L83](../../src/videofaq/answers.py#L83) | `self` | `None` | `self.db.close`
[_terms L87](../../src/videofaq/answers.py#L87) | `text: str` | `set[str]` | `set, words`
[_supported L91](../../src/videofaq/answers.py#L91) | `question: str, text: str` | `bool` | `_terms, terms.intersection, words, set, any, len, min, w.isnumeric`
[answer L120](../../src/videofaq/answers.py#L120) | `app: VideoFAQ, question: str, session_id: str \| None, ids: list[str] \| None, settings: AnswerSettings, provider: AnswerProvider \| None, memory: Memory \| None` | `Answer` | `set, app.search, evidence.sort, dict, Answer, ValueError, monotonic, json.dumps, hashlib.sha256(scope.encode()).hexdigest, memory.history`

## Independent check

Run `python -m pytest tests/test_platform.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Quote existence is weaker than question relevance. A calibrated entailment verifier could reduce false support at extra inference cost. Work scales with retrieved cue count.

**Interview prompt**  Why can an exact quote still be a bad answer?
