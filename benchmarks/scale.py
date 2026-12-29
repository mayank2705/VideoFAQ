"""Measure exact lookup at three collection sizes with fixed synthetic evidence."""

import argparse
import json
import math
import platform
import sqlite3
import statistics
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import psutil
from run import _stamp
from synthetic import HashEmbedder, Overlap

from videofaq import VideoFAQ


def measure(n, repeats):
    process = psutil.Process()
    with TemporaryDirectory() as tmp:
        db = Path(tmp) / "test.db"
        started = time.perf_counter()
        cpu = time.process_time()
        with VideoFAQ(db) as faq:
            for i in range(n // 1000):
                path = Path(tmp) / f"v{i}.srt"
                path.write_text(
                    "\n\n".join(
                        f"{j + 1}\n{_stamp(4 * j)} --> {_stamp(4 * j + 3)}\nIncident ticket{1000 * i + j} review"
                        for j in range(1000)
                    ),
                    encoding="utf8",
                )
                faq.ingest_transcript(path, f"v{i}")
        lexical = time.perf_counter() - started
        size = db.stat().st_size
        with VideoFAQ(db, embedder=HashEmbedder()) as faq:
            before = time.perf_counter()
            faq.sync()
            dense = time.perf_counter() - before
            build_cpu = time.process_time() - cpu
        print(
            json.dumps(
                dict(
                    n=n,
                    lexical_s=lexical,
                    vector_s=dense,
                    build_cpu_s=build_cpu,
                    lexical_bytes=size,
                    total_bytes=db.stat().st_size,
                )
            ),
            flush=True,
        )
        for mode in ("keyword", "bm25", "semantic", "hybrid", "reranked"):
            algorithm = "hybrid" if mode == "reranked" else mode
            with VideoFAQ(
                db,
                embedder=HashEmbedder(),
                reranker=Overlap() if mode == "reranked" else None,
            ) as faq:
                faq.search("ticket0", mode=algorithm)
                times = []
                correct = 0
                cpu = time.process_time()
                for j in range(repeats):
                    key = (j * 7919 + 41) % n
                    start = time.perf_counter()
                    hits = faq.search(f"ticket{key}", mode=algorithm)
                    times.append(1000 * (time.perf_counter() - start))
                    correct += bool(
                        hits
                        and hits[0].video_id == f"v{key // 1000}"
                        and hits[0].segment_id == key % 1000 + 1
                    )
                mem = process.memory_info()
                print(
                    json.dumps(
                        dict(
                            n=n,
                            mode=mode,
                            queries=repeats,
                            mean_ms=statistics.mean(times),
                            p50_ms=statistics.median(times),
                            p95_ms=sorted(times)[math.ceil(0.95 * repeats) - 1],
                            cpu_s=time.process_time() - cpu,
                            rss_bytes=mem.rss,
                            process_peak_bytes=getattr(mem, "peak_wset", None),
                            exact_first=correct / repeats,
                        )
                    ),
                    flush=True,
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", nargs="+", type=int, default=[1000, 10000, 100000])
    parser.add_argument("--repeats", type=int, default=20)
    args = parser.parse_args()
    print(
        json.dumps(
            dict(
                platform=platform.platform(),
                python=platform.python_version(),
                sqlite=sqlite3.sqlite_version,
                cpu=platform.processor(),
            )
        )
    )
    for n in args.sizes:
        if n < 1000 or n % 1000:
            parser.error("use positive multiples of 1000")
        measure(n, args.repeats)
