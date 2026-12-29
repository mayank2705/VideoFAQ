# Bounded chat integration

[src/videofaq/selector.py](../../src/videofaq/selector.py)

ChatSelector receives a caller-owned OpenAI-compatible client and reserves a caller-declared cost ceiling. select requests JSON with a quote position and disables SDK retries. Decision rejects extra content. Selection carries usage to the policy. No tool schema is supplied.

**Example**  index null → abstain

**Imports**  .answers, .config, json, math, pydantic. See the [import legend](index.md) for their roles.

**Imported by**  __init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[Decision L12](../../src/videofaq/selector.py#L12) | `index: int \| None` | `BaseModel` | `—`
[ChatSelector L17](../../src/videofaq/selector.py#L17) | `—` | `—` | `—`
[ChatSelector.__init__ L20](../../src/videofaq/selector.py#L20) | `self, client, model: str, *, call_cost_bound: float` | `None` | `ValueError, model.strip, math.isfinite`
[ChatSelector.estimate L31](../../src/videofaq/selector.py#L31) | `self, question: str, quotes: list[str], settings: AnswerSettings` | `float` | `—`
[ChatSelector.select L36](../../src/videofaq/selector.py#L36) | `self, question: str, quotes: list[str], settings: AnswerSettings, timeout: float` | `Selection` | `Decision.model_validate_json, Selection, RuntimeError, self.client.with_options, json.dumps`

## Independent check

Run `python -m pytest tests/test_extensions.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Only the underlying client enforces real deadlines. The declared cost is not a provider invoice. A deterministic selector avoids network processing.

**Interview prompt**  Why restrict output to an integer?
