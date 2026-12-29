# Vector providers

[src/videofaq/embeddings.py](../../src/videofaq/embeddings.py)

Embedder separates document and query input. FastEmbedder remembers model, batch size and device. _engine caches an ONNX runtime wrapper on first access. embed_documents materializes one caller batch and embed_query takes one vector. OpenAIEmbedder lazily resolves a client, orders hosted responses by original index and optionally requests smaller vectors. No chat completion occurs.

**Example**  BGE query string → 384 floats

**Imports**  collections.abc, fastembed, functools, onnxruntime, openai, typing. See the [import legend](index.md) for their roles.

**Imported by**  api, chunking, cli, indexing, search, __init__.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[Embedder L8](../../src/videofaq/embeddings.py#L8) | `name: str` | `Protocol` | `—`
[Embedder.embed_documents L12](../../src/videofaq/embeddings.py#L12) | `self, texts: Sequence[str]` | `list[list[float]]` | `—`
[Embedder.embed_query L14](../../src/videofaq/embeddings.py#L14) | `self, text: str` | `list[float]` | `—`
[FastEmbedder L17](../../src/videofaq/embeddings.py#L17) | `—` | `—` | `—`
[FastEmbedder.__init__ L20](../../src/videofaq/embeddings.py#L20) | `self, model: str='BAAI/bge-small-en-v1.5', *, batch_size: int=16, device: str='cpu', revision: str='unversioned'` | `None` | `ValueError, model.strip, revision.strip`
[FastEmbedder._engine L42](../../src/videofaq/embeddings.py#L42) | `self` | `inferred` | `@cached_property, TextEmbedding, RuntimeError, get_available_providers, ValueError`
[FastEmbedder.embed_documents L63](../../src/videofaq/embeddings.py#L63) | `self, texts: Sequence[str]` | `list[list[float]]` | `v.tolist, self._engine.embed, list`
[FastEmbedder.embed_query L70](../../src/videofaq/embeddings.py#L70) | `self, text: str` | `list[float]` | `next, iter, self._engine.query_embed`
[OpenAIEmbedder L74](../../src/videofaq/embeddings.py#L74) | `—` | `—` | `—`
[OpenAIEmbedder.__init__ L77](../../src/videofaq/embeddings.py#L77) | `self, model: str='text-embedding-3-small', *, client=None, revision: str='unversioned', dimensions: int \| None=None` | `None` | `—`
[OpenAIEmbedder._engine L94](../../src/videofaq/embeddings.py#L94) | `self` | `inferred` | `@cached_property, OpenAI, RuntimeError`
[OpenAIEmbedder.embed_documents L105](../../src/videofaq/embeddings.py#L105) | `self, texts: Sequence[str]` | `list[list[float]]` | `self._engine.embeddings.create, sorted, list`
[OpenAIEmbedder.embed_query L112](../../src/videofaq/embeddings.py#L112) | `self, text: str` | `list[float]` | `self.embed_documents`

## Independent check

Run `python -m pytest tests/test_platform.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Inference and batch memory dominate. A new tokenizer or pooling method needs a new identity even with identical width. Use a caller-supplied offline encoder when weights must be pinned.

**Interview prompt**  Why can two models of width 384 be incompatible?
