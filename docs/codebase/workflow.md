# Optional graph

[src/videofaq/workflow.py](../../src/videofaq/workflow.py)

State is a TypedDict for per-thread values. build_graph closes over the app, retrieves via ask and routes cited drafts into review only when requested. approve uses interrupt and accepts only Boolean true. Rejection replaces the response. No provider tool or autonomous action exists.

**Example**  review + resume false → rejected

**Imports**  .answers, .api, langgraph.graph, langgraph.types, typing. See the [import legend](index.md) for their roles.

**Imported by**  External callers, scripts or tests.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[State L9](../../src/videofaq/workflow.py#L9) | `question: str, session_id: str \| None, video_ids: list[str] \| None, response: Answer, approved: bool` | `TypedDict` | `—`
[build_graph L17](../../src/videofaq/workflow.py#L17) | `app: VideoFAQ, *, checkpointer=None, review: bool=False` | `inferred` | `StateGraph, builder.add_node, builder.add_edge, builder.compile, ValueError, app.ask, interrupt, builder.add_conditional_edges, RuntimeError, state.get`
[build_graph.retrieve L27](../../src/videofaq/workflow.py#L27) | `state: State` | `inferred` | `app.ask, state.get`
[build_graph.approve L35](../../src/videofaq/workflow.py#L35) | `state: State` | `inferred` | `interrupt, state['response'].citations[0].model_dump, Answer`

## Independent check

Run `python -m pytest tests/test_platform.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

One retrieval and at most one approval per run. Checkpoints can contain sensitive drafts. A direct call is simpler without review.

**Interview prompt**  Why isolate interrupt from side effects?
