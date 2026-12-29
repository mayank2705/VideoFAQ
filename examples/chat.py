"""Ask questions about the launch using persistent local conversation history."""

from contextlib import closing
from pathlib import Path

from videofaq import SQLiteMemory, VideoFAQ


def main():
    with (
        closing(SQLiteMemory("demo-history.db")) as memory,
        VideoFAQ("demo-chat.db", memory=memory) as app,
    ):
        if not app.get_video("launch"):
            app.ingest_transcript(Path(__file__).with_name("launch.srt"), "launch")
        while question := input("Question (blank to exit) > ").strip():
            print(app.ask(question, session_id="demo").model_dump_json())


if __name__ == "__main__":
    main()
