"""Search a recording or directory using the optional Faster-Whisper extra."""

import argparse
from pathlib import Path

from videofaq import VideoFAQ


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("query")
    args = parser.parse_args()
    with VideoFAQ(":memory:") as rag:
        report = rag.ingest_media(args.path, word_timestamps=True)
        for source, error in report.failed.items():
            print(f"Skipped {source}: {error}")
        for hit in rag.search(args.query):
            print(
                f"{hit.video_id} [{hit.start_time:.3f}-{hit.end_time:.3f}s] {hit.text}"
            )
            for word in rag.get_words(hit.video_id, hit.segment_id):
                print(f"  {word.start_time:.3f}-{word.end_time:.3f}s {word.word}")


if __name__ == "__main__":
    main()
