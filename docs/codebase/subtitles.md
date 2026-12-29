# Text track parsing

[src/videofaq/subtitles.py](../../src/videofaq/subtitles.py)

parse_transcript selects format by suffix, validates block structure and builds cue IDs before persistence. _seconds enforces separate grammars for decimal separators and hours. _clean joins markup, decodes entities and reports one unambiguous speaker. Invalid tails abort the complete file.

**Example**  00:02.500 → 2.5 seconds for VTT

**Imports**  .models, html, pathlib, re. See the [import legend](index.md) for their roles.

**Imported by**  api.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[_seconds L10](../../src/videofaq/subtitles.py#L10) | `value: str, vtt: bool` | `float` | `re.fullmatch, map, ValueError, match.groups`
[_clean L23](../../src/videofaq/subtitles.py#L23) | `text: str` | `tuple[str, str \| None]` | `re.sub, ' '.join, s.strip, html.unescape(text).split, html.unescape, re.findall, len, speakers.pop`
[parse_transcript L32](../../src/videofaq/subtitles.py#L32) | `path: str \| Path, video_id: str, language: str \| None=None` | `list[TranscriptSegment]` | `Path, path.suffix.lower, path.read_text(encoding='utf-8-sig').strip, re.split, ValueError, blocks.pop, block.split, lines[0].split, _clean, segments.append`

## Independent check

Run `python -m pytest tests/test_videofaq.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Whole-file UTF-8 input costs O(bytes) memory. A streaming parser would need to preserve all-or-nothing semantics.

**Interview prompt**  How does a BOM change the first block?
