import argparse
import sqlite3
import sys

from .api import VideoFAQ
from .media import FasterWhisper, OpenAIWhisper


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
    media = commands.add_parser(
        "ingest-media", help="Transcribe a local file or directory"
    )
    media.add_argument("path")
    media.add_argument("--video-id", help="Override the ID for one file")
    media.add_argument("--language")
    media.add_argument(
        "--provider", choices=["faster-whisper", "whisper"], default="faster-whisper"
    )
    media.add_argument("--model", default="tiny")
    media.add_argument("--word-timestamps", action="store_true")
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
            elif args.command == "ingest-media":
                provider = (
                    FasterWhisper
                    if args.provider == "faster-whisper"
                    else OpenAIWhisper
                )
                for doc in rag.ingest_media(
                    args.path,
                    video_id=args.video_id,
                    transcriber=provider(args.model),
                    language=args.language,
                    word_timestamps=args.word_timestamps,
                ):
                    print(f"Imported {doc.video_id} ({doc.source})")
            else:
                results = rag.search(args.query, args.top_k)
                if not results:
                    print("No matches.")
                for hit in results:
                    print(
                        f"{hit.video_id}#{hit.segment_id} [{hit.start_time:.3f}-{hit.end_time:.3f}s] {hit.text}"
                    )
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        print(f"videofaq: {exc}", file=sys.stderr)
        return 1
    return 0
