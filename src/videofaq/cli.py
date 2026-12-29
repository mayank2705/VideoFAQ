import argparse
import sqlite3
import sys

from .api import VideoFAQ
from .embeddings import FastEmbedder
from .media import FasterWhisper, OpenAIWhisper


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="videofaq")
    parser.add_argument(
        "--db", default="video.db", help="SQLite file (default video.db)"
    )
    parser.add_argument(
        "--semantic",
        action="store_true",
        help="Also search by meaning, using a local FastEmbed model",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    ingest = commands.add_parser("ingest", help="Import an SRT or WebVTT file")
    ingest.add_argument("path")
    ingest.add_argument("--video-id", required=True)
    ingest.add_argument("--title")
    media = commands.add_parser(
        "ingest-media", help="Transcribe a local file or directory"
    )
    media.add_argument("path")
    media.add_argument("--video-id", help="Override the ID for one file")
    media.add_argument(
        "--provider", choices=["faster-whisper", "whisper"], default="faster-whisper"
    )
    media.add_argument("--model", help="Whisper model name or local path")
    media.add_argument("--word-timestamps", action="store_true")
    for command in [ingest, media]:
        command.add_argument("--language", default="en")
        command.add_argument("--url", help="Address of the video, used for links")
        command.add_argument(
            "--replace", action="store_true", help="Replace an existing video"
        )
    search = commands.add_parser("search", help="Find the best matching moments")
    search.add_argument("query")
    search.add_argument("--top-k", type=int, default=5)
    search.add_argument(
        "--video-id", action="append", help="Search only this video (repeatable)"
    )
    search.add_argument("--explain", action="store_true")
    search.add_argument("--mode", choices=["keyword", "bm25", "semantic", "hybrid"])
    ask = commands.add_parser("ask", help="Quote supporting evidence or abstain")
    ask.add_argument("question")
    ask.add_argument("--video-id", action="append")
    commands.add_parser("info", help="Show SQLite index metadata")
    commands.add_parser("list", help="List the imported videos")
    delete = commands.add_parser("delete", help="Remove a video")
    delete.add_argument("video_id")
    commands.add_parser("sync", help="Embed videos that --semantic cannot search yet")
    return parser


def _run(rag: VideoFAQ, args: argparse.Namespace) -> int:
    if args.command == "ingest":
        doc = rag.ingest_transcript(
            args.path,
            args.video_id,
            title=args.title,
            language=args.language,
            source_url=args.url,
            replace=args.replace,
        )
        print(f"Imported {doc.video_id} ({doc.source})")
    elif args.command == "ingest-media":
        provider = FasterWhisper if args.provider == "faster-whisper" else OpenAIWhisper
        report = rag.ingest_media(
            args.path,
            video_id=args.video_id,
            transcriber=provider(args.model) if args.model else provider(),
            language=args.language,
            word_timestamps=args.word_timestamps,
            source_url=args.url,
            replace=args.replace,
        )
        for doc in report.imported:
            print(f"Imported {doc.video_id} ({doc.source})")
        for video_id in report.skipped:
            print(f"Unchanged {video_id}")
        for source, error in report.failed.items():
            print(f"Failed {source}: {error}", file=sys.stderr)
        return 1 if report.failed else 0
    elif args.command == "search":
        results = rag.search(
            args.query,
            args.top_k,
            video_ids=args.video_id,
            mode=args.mode,
            explain=args.explain,
        )
        if args.explain:
            print(results.diagnostics.model_dump_json(), file=sys.stderr)
        if not results:
            print("No matches.")
        for hit in results:
            print(
                f"{hit.video_id}#{hit.segment_id} "
                f"[{hit.start_time:.3f}-{hit.end_time:.3f}s] {hit.text}"
            )
            if hit.deep_link:
                print(f"  {hit.deep_link}")
    elif args.command == "ask":
        reply = rag.ask(args.question, video_ids=args.video_id)
        print(reply.answer)
        for cite in reply.citations:
            print(
                f"{cite.video_id}#{cite.segment_id} [{cite.start_time:.3f}-{cite.end_time:.3f}s]"
            )
    elif args.command == "info":
        import json

        print(json.dumps(rag.get_index_info()))
    elif args.command == "list":
        for doc in rag.videos():
            print(f"{doc.video_id} ({doc.title})")
    elif args.command == "delete":
        if not rag.delete_video(args.video_id):
            raise ValueError(f"No such video: {args.video_id}")
        print(f"Deleted {args.video_id}")
    else:
        for video_id in rag.sync():
            print(f"Indexed {video_id}")
    return 0


def main() -> int:
    args = _parser().parse_args()
    semantic = (
        args.semantic
        or args.command == "sync"
        or getattr(args, "mode", None) in ("semantic", "hybrid")
    )
    try:
        with VideoFAQ(args.db, embedder=FastEmbedder() if semantic else None) as rag:
            return _run(rag, args)
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        print(f"videofaq: {exc}", file=sys.stderr)
        return 1
