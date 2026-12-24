import argparse
import sqlite3
import sys

from .api import VideoFAQ


def main() -> int:
    parser = argparse.ArgumentParser(prog="videofaq")
    parser.add_argument(
        "--db", default="video.db", help="SQLite file (default video.db)"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    ingest = commands.add_parser("ingest", help="Import an SRT or WebVTT file")
    ingest.add_argument("path")
    ingest.add_argument("--video-id", required=True)
    ingest.add_argument("--title")
    ingest.add_argument("--language")
    search = commands.add_parser("search", help="Find matching subtitle cues")
    search.add_argument("query")
    search.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()
    try:
        with VideoFAQ(args.db) as rag:
            if args.command == "ingest":
                doc = rag.ingest_transcript(
                    args.path, args.video_id, title=args.title, language=args.language
                )
                print(f"Imported {doc.video_id} ({doc.source})")
            else:
                results = rag.search(args.query, args.top_k)
                if not results:
                    print("No matches.")
                for hit in results:
                    print(
                        f"{hit.video_id}#{hit.segment_id} [{hit.start_time:.3f}-{hit.end_time:.3f}s] {hit.text}"
                    )
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(f"videofaq: {exc}", file=sys.stderr)
        return 1
    return 0
