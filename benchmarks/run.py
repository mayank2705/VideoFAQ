"""Measure search quality on synthetic English transcripts with labelled answers.

python benchmarks/run.py              keyword search
python benchmarks/run.py --semantic   keyword and vector search
"""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from videofaq import FastEmbedder, VideoFAQ

DATA = Path(__file__).with_name("english.json")
SECONDS_PER_WORD = 0.4


def transcript(sentences: list[dict]) -> tuple[str, list[tuple[float, float]]]:
    """Return SRT text and the time range of each sentence."""
    blocks, times, clock = [], [], 0.0
    for number, sentence in enumerate(sentences, 1):
        start = clock + sentence["pause"]
        clock = start + SECONDS_PER_WORD * len(sentence["text"].split())
        times.append((round(start, 3), round(clock, 3)))
        blocks.append(
            f"{number}\n{_stamp(start)} --> {_stamp(clock)}\n{sentence['text']}"
        )
    return "\n\n".join(blocks), times


def _stamp(seconds: float) -> str:
    ms = round(seconds * 1000)
    return (
        f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    )


def evaluate(faq: VideoFAQ, questions: list[dict], times: dict, verbose=False) -> dict:
    """Score each question by the passage found and the moment it points to."""
    totals = {}
    for item in questions:
        hits = faq.search(item["question"], top_k=5)
        row = totals.setdefault(
            item["kind"], {"n": 0, "first": 0, "top5": 0, "near": 0}
        )
        row["n"] += 1
        if item["video"] is None:
            row["first"] += not hits
            top = max((h.similarity or 0 for h in hits), default=0)
            if verbose:
                print(f"  none  {top:.2f} {item['question']} -> {len(hits)} results")
            continue
        ranges = [times[item["video"]][n - 1] for n in item["sentences"]]
        found = [
            hit.video_id == item["video"]
            and any(
                hit.chunk.start_time < b and hit.chunk.end_time > a for a, b in ranges
            )
            for hit in hits
        ]
        near = bool(hits) and found[0] and abs(hits[0].start_time - ranges[0][0]) <= 10
        row["first"] += bool(found and found[0])
        row["top5"] += any(found)
        row["near"] += near
        if verbose and not near:
            got = f"{hits[0].video_id} {hits[0].start_time:.0f}s" if hits else "nothing"
            print(f"  miss  {item['question']} -> {got}, expected {ranges[0][0]:.0f}s")
    return totals


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--semantic", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    data = json.loads(DATA.read_text(encoding="utf-8"))
    embedder = FastEmbedder() if args.semantic else None
    with TemporaryDirectory() as tmp, VideoFAQ(":memory:", embedder=embedder) as faq:
        times = {}
        for video_id, video in data["videos"].items():
            path = Path(tmp) / f"{video_id}.srt"
            text, times[video_id] = transcript(video["sentences"])
            path.write_text(text, encoding="utf-8")
            faq.ingest_transcript(path, video_id, title=video["title"])
        totals = evaluate(faq, data["questions"], times, args.verbose)
    print(f"{'questions':12}{'count':>6}{'first':>8}{'top 5':>8}{'within 10 s':>13}")
    for kind, row in totals.items():
        if kind == "none":
            print(f"{'unanswerable':12}{row['n']:>6}   {row['first']} returned nothing")
        else:
            cells = [row[k] / row["n"] for k in ("first", "top5", "near")]
            print(
                f"{kind:12}{row['n']:>6}{cells[0]:>8.0%}{cells[1]:>8.0%}{cells[2]:>13.0%}"
            )


if __name__ == "__main__":
    main()
