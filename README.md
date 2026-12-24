# VideoFAQ

Find the moment a team discussed a rollout risk or explained a training procedure. VideoFAQ searches local subtitle files and returns the recording ID, cue text and time range for each match. It works offline after installation.

## Install from this checkout

Use Python 3.11 or later. In PowerShell at the project root with Python 3.11 installed, run

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install .
python examples/demo.py
```

With uv, use `uv venv --python 3.11` and `uv pip install .`, then activate the environment as above.

## Quick start

Run from the repository root with a fresh database.

```python
from videofaq import VideoFAQ

with VideoFAQ(database_path="video.db") as rag:
    rag.ingest_transcript("examples/launch.srt", video_id="launch")
    rag.ingest_transcript("examples/training.vtt", video_id="training")
    for hit in rag.search("payment gateway failure", top_k=5):
        print(f"{hit.video_id} [{hit.start_time:.3f}-{hit.end_time:.3f}s] {hit.text}")
```

Expected output from the synthetic samples

```text
launch [12.250-17.800s] A payment gateway failure will pause the rollout.
training [8.500-12.000s] Verify the payment reference before issuing a refund.
```

For subsequent runs, skip ingestion and reopen the database. The [demo](examples/demo.py) uses a fresh temporary directory each time.

### CLI

```powershell
videofaq --db demo.db ingest examples/launch.srt --video-id launch --title "Launch meeting"
videofaq --db demo.db ingest examples/training.vtt --video-id training
videofaq --db demo.db search "payment gateway failure" --top-k 5
```

## How it works

```mermaid
flowchart LR
    Files[SRT / WebVTT] --> Parser[Parse and validate cues]
    Parser --> DB[(SQLite)]
    Query[Query words] --> Rank[Rank matching cues]
    DB --> Rank
    Rank --> Results[Text and timestamp citations]
```

Milestone 1 supports UTF-8 text tracks, persistent recording metadata, Unicode keyword search across recordings and typed results through Python. The CLI uses the same API. See [input and search behavior](docs/usage.md).

## Limits and roadmap

Search scans all cues and matches whole words. Timing precision depends on the source subtitles. There is no video decoding, transcription, semantic retrieval, answer generation or FAQ generation yet. The [roadmap](ROADMAP.md) starts with local media ingestion and optional CPU transcription.

## Contributing

Install the development extras and run pytest and Ruff as described in [CONTRIBUTING.md](CONTRIBUTING.md). Use synthetic transcripts for bug reports.

Original project code is available under the [MIT License](LICENSE).
