"""Process a durable local queue until idle."""

from contextlib import closing
from pathlib import Path
from sys import argv

from videofaq import VideoFAQ
from videofaq.jobs import IngestionQueue


def main():
    with closing(IngestionQueue("demo-jobs.db")) as jobs, VideoFAQ("demo.db") as app:
        ids = [jobs.enqueue(Path(arg), Path(arg).stem) for arg in argv[1:]]
        while jobs.run_one(app):
            pass
        for job in ids:
            print(job, jobs.status(job))


if __name__ == "__main__":
    main()
