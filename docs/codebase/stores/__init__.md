# Adapter exports

[src/videofaq/stores/__init__.py](../../../src/videofaq/stores/__init__.py)

Central module exports the VectorStore protocol and existing store classes. FAISS is selected by backend name. SDK imports stay in adapter methods to isolate dependency costs.

**Example**  import LocalStore from videofaq.stores → class

**Imports**  .azure, .base, .chroma, .local, .pgvector, .qdrant. See the [import legend](../index.md) for their roles.

**Imported by**  api, indexing, search, __init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

No constructors or function definitions. Inspect the import bindings.

## Independent check

Run `python -m pytest tests/test_stores.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

A top-level SDK import could break the lightweight package. Lazy names are an alternative.

**Interview prompt**  Why test imports in a fresh interpreter?
