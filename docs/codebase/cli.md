# Shell boundary

[src/videofaq/cli.py](../../src/videofaq/cli.py)

_parser defines flags and subcommands. main selects models and converts known storage or provider errors to a nonzero exit status. _run invokes the library and separates ordinary results from diagnostics. Search output includes real transcript text.

**Example**  ask gateway → quote and citation

**Imports**  .api, .embeddings, .media, argparse, json, sqlite3, sys. See the [import legend](index.md) for their roles.

**Imported by**  External callers, scripts or tests.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[_parser L10](../../src/videofaq/cli.py#L10) | `—` | `argparse.ArgumentParser` | `argparse.ArgumentParser, parser.add_argument, parser.add_subparsers, commands.add_parser, ingest.add_argument, media.add_argument, search.add_argument, ask.add_argument, delete.add_argument, command.add_argument`
[_run L60](../../src/videofaq/cli.py#L60) | `rag: VideoFAQ, args: argparse.Namespace` | `int` | `rag.ingest_transcript, print, rag.ingest_media, report.failed.items, rag.search, rag.ask, provider, results.diagnostics.model_dump_json, json.dumps, rag.videos`
[main L132](../../src/videofaq/cli.py#L132) | `—` | `int` | `_parser().parse_args, _parser, getattr, VideoFAQ, _run, print, FastEmbedder`

## Independent check

Run `python -m pytest tests/test_cli.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Every invocation opens a collection. Formatting changes may break scripts. JSON output could be a separately versioned command.

**Interview prompt**  Why send diagnostics to stderr?
