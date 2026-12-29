# Unicode normalization

[src/videofaq/text.py](../../src/videofaq/text.py)

words casefolds and NFC-normalizes before retaining alphanumeric characters and combining marks. content_words removes English fillers except when all words are fillers. The shared policy aligns extraction with queries as far as possible. Porter stemming takes place later in SQLite.

**Example**  पेमेंट गेटवे → two words

**Imports**  unicodedata. See the [import legend](index.md) for their roles.

**Imported by**  answers, api, chunking, search.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[words L21](../../src/videofaq/text.py#L21) | `text: str` | `list[str]` | `unicodedata.normalize, text.casefold, ''.join, c.isalnum, unicodedata.category(c).startswith, unicodedata.category`
[content_words L29](../../src/videofaq/text.py#L29) | `text: str` | `list[str]` | `words`

## Independent check

Run `python -m pytest tests/test_configuration.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

O(characters) time and space. Casefolding and SQLite normalization can differ. Language-specific analyzers require new regression data.

**Interview prompt**  Why can a regex split a Hindi word?
