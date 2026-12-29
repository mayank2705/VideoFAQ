# Supplying implementations

`examples/configurations.py --backend custom` runs OneCue and Reverse. OneCue returns groups of IDs, leaving text and timing reconstruction to VideoFAQ. Reverse delegates to an independent source to avoid recursively calling itself. The toy policy reverses retrieved order only to demonstrate control.

```python
from videofaq import VideoFAQ


class Counting:
    name = "synthetic-count"
    revision = "1"

    def embed_documents(self, texts):
        return [self.embed_query(t) for t in texts]

    def embed_query(self, text):
        return [float(text.casefold().count("payment")), 1.0]


with VideoFAQ(":memory:", embedder=Counting()) as app:
    app.ingest_transcript("examples/launch.srt", "demo")
    print(app.search("payment", explain=True).diagnostics)
```

This test needs NumPy. The constant last coordinate avoids zero length. The two dimensions have no learned semantics. Try replacing the query vector with three values and verify rejection.

For an optional chat selector inject `ChatSelector(client, "deployment-name", call_cost_bound=0)` for a free local OpenAI-compatible endpoint. Pass it as answer_provider. For a hosted transport configure a conservative positive bound and a sufficient AnswerSettings.max_cost. Client must implement with_options and chat.completions.create, JSON mode, temperature and max_completion_tokens. Disable tools and SDK retries. A malformed index cannot fabricate a citation. A provider can still select irrelevant evidence. Real chat endpoints untested.

Run `python -m pytest tests/test_extensions.py tests/test_configuration.py -q`. Use the store fixture in test_stores.py when adding a database. A Pinecone adapter would need scoped namespace management, ID filtering, full metadata round trips, dimension checks and idempotent deletion. No Pinecone adapter ships.
