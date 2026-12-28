# VideoFAQ

Find the moment a team discussed a rollout risk or explained a training procedure. VideoFAQ searches local subtitles and transcribed recordings, returning the recording ID, text and time range for each match. Subtitle search works offline after installation.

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

## Transcribe local media

Choose one optional CPU provider. Faster-Whisper uses INT8 and defaults to the `tiny` model. Replace the example paths with your own recordings.

```powershell
python -m pip install ".[faster-whisper]"
videofaq --db media.db ingest-media meeting.mp4 --video-id meeting --word-timestamps
videofaq --db media.db search "launch"
python examples/media.py recordings "launch"
```

For local OpenAI Whisper, install `python -m pip install ".[whisper]"`, make `ffmpeg` available on PATH and pass `--provider whisper` to `ingest-media`. Both providers accept `--model` and an optional language code such as `--language en`. The first use of a named model downloads weights. Inference runs locally without API keys. For offline use, provide a local model directory for Faster-Whisper or a local checkpoint file for Whisper.

```python
from videofaq import FasterWhisper, VideoFAQ

with VideoFAQ("team.db") as rag:
    rag.ingest_media(
        "recordings", transcriber=FasterWhisper("tiny"), word_timestamps=True
    )
    for hit in rag.search("launch"):
        for word in rag.get_words(hit.video_id, hit.segment_id):
            print(word.word, word.start_time, word.end_time)
```

Directories are searched recursively for MP4, MKV, MOV, WebM, AVI, WAV, MP3, FLAC, M4A and OGG. IDs default to filenames or relative paths including extensions. Only single files accept `--video-id`. Each file commits separately in sorted order. A duplicate or failed transcription stops the batch and preserves earlier imports.

Search returns segment timestamps. Word timings are optional estimates in seconds. Words with no positive duration are omitted. `get_words` returns an empty list when timings are unavailable, including for existing subtitles. You can supply a custom `Transcriber` that returns a `Transcription` of validated `SpeechSegment` objects.

## How it works

```mermaid
flowchart LR
    Files[SRT / WebVTT] --> Parser[Parse and validate cues]
    Parser --> DB[(SQLite)]
    Media[Local recordings] --> Provider[CPU transcription]
    Provider --> DB
    Query[Query words] --> Rank[Rank matching cues]
    DB --> Rank
    Rank --> Results[Text and timestamp citations]
```

The CLI and Python API use the same Unicode search and persistent recording metadata. See [subtitle input and search behavior](docs/usage.md).

## Limits and roadmap

Search scans all cues and matches whole words. Timing precision depends on the subtitles or transcription model. Semantic retrieval, answer generation and FAQ generation are planned. See the [roadmap](ROADMAP.md).

## Contributing

Install the development extras and run pytest and Ruff as described in [CONTRIBUTING.md](CONTRIBUTING.md). Use synthetic transcripts for bug reports.

Original project code is available under the [MIT License](LICENSE).
