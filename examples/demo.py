from pathlib import Path
from tempfile import TemporaryDirectory

from videofaq import VideoFAQ

samples = Path(__file__).resolve().parent


def main() -> None:
    with TemporaryDirectory() as tmp:
        database = Path(tmp) / "demo.db"
        with VideoFAQ(database) as rag:
            rag.ingest_transcript(samples / "launch.srt", video_id="launch")
            rag.ingest_transcript(samples / "training.vtt", video_id="training")
        with VideoFAQ(database) as rag:
            for result in rag.search("payment gateway failure"):
                print(
                    f"{result.video_id} [{result.start_time:.3f}-{result.end_time:.3f}s] {result.text}"
                )


if __name__ == "__main__":
    main()
