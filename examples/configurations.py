"""Run from checkout. With no flags only the offline keyword engines run."""

from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path

from videofaq import FastEmbedder, QdrantStore, VideoFAQ

sample = Path(__file__).with_name("launch.srt")
question = "What happens if the payment gateway fails during deployment?"


class OneCue:
    name = "one-cue-v1"

    def group(self, segments, settings):
        return [[s.segment_id] for s in segments]


class Reverse:
    """Illustrate overriding order using the results from an existing library instance."""

    def __init__(self, source):
        self.source = source

    def search(self, query, top_k, *, video_ids):
        return self.source.search(query, top_k, video_ids=video_ids)[::-1]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--backend",
        choices=["sqlite", "faiss", "qdrant", "custom", "openai"],
        default="sqlite",
    )
    parser.add_argument("--model", default="BAAI/bge-small-en-v1.5")
    args = parser.parse_args()
    with ExitStack() as stack:
        options = {}
        if args.backend in ("faiss", "qdrant"):
            options["embedder"] = FastEmbedder(args.model)
            if args.backend == "faiss":
                options["vector_backend"] = "faiss"
            else:
                from qdrant_client import QdrantClient

                client = QdrantClient(":memory:")
                stack.callback(client.close)
                options["store"] = QdrantStore(client)
        elif args.backend == "custom":
            source = stack.enter_context(VideoFAQ(":memory:", chunker=OneCue()))
            source.ingest_transcript(sample, "demo")
            options.update(chunker=OneCue(), retriever=Reverse(source))
        elif args.backend == "openai":
            options["embedding_provider"] = "openai"
        app = stack.enter_context(VideoFAQ(":memory:", **options))
        app.ingest_transcript(sample, "demo")
        for mode in app.get_capabilities()["modes"]:
            hits = app.search(question, mode=mode, explain=True)
            print(hits.diagnostics.model_dump_json(indent=2))
        print(app.ask(question).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
