# Public surface

[src/videofaq/__init__.py](../../src/videofaq/__init__.py)

Users import VideoFAQ from one namespace. Exports bind classes once without constructing them. API modules define behavior and this file makes names discoverable. __all__ defines wildcard imports. The optional service, worker and graph keep their own imports.

**Example**  from videofaq import VideoFAQ → class, no DB

**Imports**  .answers, .api, .chunking, .config, .embeddings, .media, .models, .retrieval, .selector, .stores. See the [import legend](index.md) for their roles.

**Imported by**  External callers, scripts or tests.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

No constructors or function definitions. Inspect the import bindings.

## Independent check

Run `python -m pytest tests/test_configuration.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Changing a re-export can break all existing importers. Lazy __getattr__ would complicate type checking.

**Interview prompt**  Which import would accidentally require an SDK for every user?
