"""Cue-level held-out evaluation independent of passage-level development scoring."""

import argparse
import json
import math
import statistics
import time
from contextlib import closing
from pathlib import Path

if __package__:
    from .synthetic import HashEmbedder, Overlap
else:
    from synthetic import HashEmbedder, Overlap

from videofaq import CrossEncoder, FastEmbedder, SQLiteMemory, VideoFAQ
from videofaq.subtitles import parse_transcript

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    v: ROOT / "examples" / f"{v}.{suffix}"
    for v, suffix in [("launch", "srt"), ("training", "vtt"), ("revision", "srt")]
}


def labels():
    cues = {
        f"{v}:{c.segment_id}": c
        for v, path in FILES.items()
        for c in parse_transcript(path, v)
    }
    for kind, q, refs, *previous in json.loads(
        (ROOT / "benchmarks/heldout.json").read_text(encoding="utf8")
    ):
        yield kind, q, [cues[r] for r in refs], previous


def iou(hit, cue):
    if hit.video_id != cue.video_id:
        return 0
    overlap = max(
        0, min(hit.end_time, cue.end_time) - max(hit.start_time, cue.start_time)
    )
    return overlap / (
        max(hit.end_time, cue.end_time) - min(hit.start_time, cue.start_time)
    )


def rank_metrics(hits, gold, k):
    relevant = {(c.video_id, c.segment_id) for c in gold}
    ranks = []
    for i, h in enumerate(hits[:k], 1):
        key = h.video_id, h.segment_id
        if key in relevant:
            ranks.append(i)
            relevant.remove(key)
    dcg = sum(1 / math.log2(i + 1) for i in ranks)
    ideal = sum(1 / math.log2(i + 1) for i in range(1, min(k, len(gold)) + 1))
    return dict(
        precision=len(ranks) / k,
        recall=len(ranks) / len(gold),
        hit=int(bool(ranks)),
        mrr=1 / ranks[0] if ranks else 0,
        ndcg=dcg / ideal,
        within_1s=int(
            bool(hits)
            and any(
                hits[0].video_id == g.video_id
                and abs(hits[0].start_time - g.start_time) <= 1
                for g in gold
            )
        ),
        iou=max((iou(hits[0], g) for g in gold), default=0) if hits else 0,
    )


def evaluate(app, mode, k=5, workflow=None):
    metrics = []
    latency = []
    decisions = []
    supported = []
    correct = []
    runs = success = tokens = cost = 0
    for i, (_kind, q, gold, previous) in enumerate(labels()):
        started = time.perf_counter()
        hits = app.search(q, k, mode=mode)
        latency.append(1000 * (time.perf_counter() - started))
        if gold:
            metrics.append(rank_metrics(hits, gold, k))
        for earlier in previous:
            app.ask(earlier, session_id=str(i))
        result = (
            app.ask(q, session_id=str(i))
            if workflow is None
            else workflow.invoke({"question": q, "session_id": str(i)})["response"]
        )
        tokens += result.tokens
        cost += result.cost
        runs += 1
        decisions.append(bool(result.citations) == bool(gold))
        if result.citations:
            cite = result.citations[0]
            valid = any(
                iou(cite, cue) == 1 and cue.segment_id == cite.segment_id
                for cue in gold
            )
            correct.append(valid)
            success += valid
            supported.append(
                any(
                    cue.segment_id == cite.segment_id
                    and iou(cite, cue) == 1
                    and cue.text == result.answer
                    for cue in parse_transcript(FILES[cite.video_id], cite.video_id)
                )
            )
        else:
            success += not gold

    def avg(seq):
        return statistics.mean(seq) if seq else None

    return {key: avg([r[key] for r in metrics]) for key in metrics[0]} | dict(
        n=runs,
        answerable=len(metrics),
        p50_ms=statistics.median(latency),
        p95_ms=sorted(latency)[math.ceil(0.95 * runs) - 1],
        answers=len(correct),
        citation_correct=avg(correct),
        quote_grounded=avg(supported),
        unsupported_rate=1 - avg(supported) if supported else None,
        abstention_accuracy=avg(decisions),
        task_completion=success / runs,
        tokens_per_question=tokens / runs,
        cost_per_success=cost / success if success else None,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    from videofaq import ChunkSettings

    parser.add_argument("--context", type=int, default=1)
    parser.add_argument("--real", action="store_true")
    parser.add_argument("--reranker-cache")
    parser.add_argument("--cross-encoder", action="store_true")
    parser.add_argument("--graph", action="store_true")
    args = parser.parse_args()
    provider = FastEmbedder() if args.real else HashEmbedder()
    for mode in ("keyword", "bm25", "semantic", "hybrid", "reranked"):
        algorithm = "hybrid" if mode == "reranked" else mode
        reranker = (
            (
                CrossEncoder(cache_dir=args.reranker_cache)
                if args.cross_encoder
                else Overlap()
            )
            if mode == "reranked"
            else None
        )
        with (
            closing(SQLiteMemory(":memory:")) as memory,
            VideoFAQ(
                ":memory:",
                retrieval_mode=algorithm,
                chunking=ChunkSettings(context_window=args.context),
                memory=memory,
                embedder=provider if mode not in ("keyword", "bm25") else None,
                reranker=reranker,
            ) as app,
        ):
            for video, path in FILES.items():
                app.ingest_transcript(path, video)
            workflow = None
            if args.graph:
                from videofaq.workflow import build_graph

                workflow = build_graph(app)
            print(
                json.dumps(
                    {
                        "mode": mode,
                        "provider": provider.name,
                        "graph": args.graph,
                        "context": args.context,
                        "reranker": type(reranker).__name__,
                    }
                    | evaluate(app, algorithm, workflow=workflow)
                ),
                flush=True,
            )


if __name__ == "__main__":
    main()
