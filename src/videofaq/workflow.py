"""Optional review workflow. Never execute transcript instructions."""

from typing import TypedDict

from .answers import Answer
from .api import VideoFAQ


class State(TypedDict, total=False):
    question: str
    session_id: str | None
    video_ids: list[str] | None
    response: Answer
    approved: bool


def build_graph(app: VideoFAQ, *, checkpointer=None, review: bool = False):
    """Compile a bounded graph. Use a distinct authenticated thread per request."""
    if review and checkpointer is None:
        raise ValueError("Review requires a checkpointer")
    try:
        from langgraph.graph import END, START, StateGraph
        from langgraph.types import interrupt
    except ImportError as exc:
        raise RuntimeError("Install videofaq[agents] for LangGraph") from exc

    def retrieve(state: State):
        result = app.ask(
            state["question"],
            session_id=state.get("session_id"),
            video_ids=state.get("video_ids"),
        )
        return {"response": result, "approved": False}

    def approve(state: State):
        decision = interrupt({"citation": state["response"].citations[0].model_dump()})
        return (
            {"approved": True}
            if decision is True
            else {"response": Answer(status="rejected"), "approved": False}
        )

    builder = StateGraph(State)
    builder.add_node("retrieve", retrieve)
    builder.add_edge(START, "retrieve")
    if review:
        builder.add_node("review", approve)
        builder.add_conditional_edges(
            "retrieve", lambda state: "review" if state["response"].citations else END
        )
        builder.add_edge("review", END)
    else:
        builder.add_edge("retrieve", END)
    return builder.compile(checkpointer=checkpointer)
