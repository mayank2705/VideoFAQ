# Windows self-test

Use a fresh local checkout and a synthetic database. Run commands from the repository root in VS Code PowerShell. Pick the same interpreter with Python: Select Interpreter. If activation is disabled use the environment's full python.exe path. The verification log uses an isolated .venv-eval, Python 3.11.18 and local temporary storage.

## Install and validate

```powershell
py -3.11 -m venv .venv-check
.\.venv-check\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pip check
python -c "import videofaq,sys; print(sys.executable,videofaq.__file__)"
python -m pytest -q -rs
ruff check .
ruff format --check .
python examples/demo.py
videofaq --help
```

Core only uses `python -m pip install -e .`. Choose optional groups individually. `python -m pip install -e ".[config,embeddings,faiss,qdrant,azure,api,agents]" httpx` enables the tested optional paths. The SDK installs are separate from model downloads. Additional groups are whisper, faster-whisper, chroma, pgvector, openai and evaluation. No registry publication assumed. If temp files fail, create a directory with `New-Item -ItemType Directory -Force .cache` then set `$env:TEMP="$PWD\.cache"` and `$env:TMP=$env:TEMP`. Use `python -m pytest -p no:cacheprovider`.

## Exercise real entry points

```powershell
videofaq --db demo.db ingest examples/launch.srt --video-id launch
videofaq --db demo.db ingest examples/training.vtt --video-id training
videofaq --db demo.db list
videofaq --db demo.db search "payment gateway failure" --mode keyword
videofaq --db demo.db search "payment gateway failure" --mode bm25 --explain
videofaq --db demo.db ask "What happens if the payment gateway fails during deployment?"
videofaq --db demo.db ask "What is the refund deadline?"
videofaq --db demo.db info
python examples/configurations.py
python examples/configurations.py --backend custom
python examples/chat.py
python examples/worker.py examples/launch.srt
```

Each CLI process reopens the file. If repeating ingestion use --replace deliberately or start with a new name. At the chat prompt enter `payment gateway`, then an empty line. Reopen and enter `What happens if it fails?`. Never share demo-chat.db or demo-history.db. The worker uses demo.db and demo-jobs.db. Queue only trusted local files. Run it again without arguments to drain pending work after a crash.

## Inspect SQLite and model paths

```powershell
python -c "import sqlite3; c=sqlite3.connect('demo.db'); print(c.execute('pragma user_version').fetchone()); print(c.execute('select video_id,count(*) from segments group by video_id').fetchall()); c.close()"
python -m pip install -e ".[embeddings,faiss,qdrant]"
videofaq --db demo.db sync
videofaq --db demo.db search "Which outage causes deployment to stop?" --mode semantic --explain
videofaq --db demo.db search "Which outage causes deployment to stop?" --mode hybrid --explain
python -c "import sqlite3; c=sqlite3.connect('demo.db'); print(c.execute('select length(vector)/4,count(*) from vectors group by 1').fetchall()); print(c.execute('select length(vector)/4,count(*) from segment_vectors group by 1').fetchall()); c.close()"
python examples/configurations.py --backend faiss
python examples/configurations.py --backend qdrant
```

The first real model invocation can download files. Offline with a complete existing FastEmbed cache, set FASTEMBED_CACHE_PATH to its parent directory and HF_HUB_OFFLINE=1. Use [migration](index-migration.md) on a copy to change models.

## Optional media and HTTP

```powershell
python -m pip install -e ".[faster-whisper]"
videofaq --db media.db ingest-media .\sample.mp4 --video-id clip --word-timestamps
python examples/media.py .\sample.mp4 "payment"
winget install --id Gyan.FFmpeg --exact
ffmpeg -version
python -m pip install -e ".[whisper]"
videofaq --db media.db ingest-media .\sample.mp4 --video-id clip2 --provider whisper --model base
```

Use your own nonsensitive speech fixture. FFmpeg on PATH is for the second provider. Reopen PowerShell after installation. No need to install both. CPU models can take minutes. Confirm speech timestamps against the recording and silent audio separately. No fresh real speech or FFmpeg install was attempted in verification.

With the two ingested clips in demo.db, start a local ASGI server. Generate a temporary token, keeping it in this shell. The PowerShell job inherits the current folder through explicit arguments.

```powershell
python -m pip install -e ".[api]" httpx
$env:VIDEOFAQ_DEMO_TOKEN = [guid]::NewGuid().ToString("N")
$python = (Get-Command python).Source
$job = Start-Job -ArgumentList $PWD.Path,$python,$env:VIDEOFAQ_DEMO_TOKEN -ScriptBlock {
    param($folder,$exe,$token)
    Set-Location -LiteralPath $folder
    $env:VIDEOFAQ_DEMO_TOKEN = $token
    & $exe -m uvicorn examples.server:app --host 127.0.0.1 --port 8000
}
Start-Sleep -Seconds 4
Invoke-RestMethod http://127.0.0.1:8000/ready
$headers = @{Authorization="Bearer $env:VIDEOFAQ_DEMO_TOKEN"}
Invoke-RestMethod http://127.0.0.1:8000/ask -Method Post -Headers $headers -ContentType application/json -Body '{"question":"payment gateway"}'
Receive-Job $job -Keep
```

For Swagger UI open http://127.0.0.1:8000/docs, authorize with the local token, then POST /search with the same body. After testing run `Stop-Job $job` and `Remove-Job $job`. No Docker Compose or Redis service ships. HTTP handlers were exercised using TestClient and a loopback Uvicorn server. Readiness, Swagger HTML, OpenAPI JSON and a cited answer returned HTTP 200. Avoid logging request bodies, tokens and transcripts.

## Regression and measurement matrix

Scenario | Command and input | Expected / observed in verification | Failure response
---|---|---|---
Local demo | `python examples/demo.py` | launch 12.250 then training 8.500, observed | Check editable source and temp access.
CLI | ingest and ask commands above | Both imports succeeded. Correct quoted pause and abstention observed. | Existing ID raises error. Inspect list and path.
Session | chat restart above | launch#2 on both runs, observed | Keep session ID, scope, DB and collection version fixed.
Queue | worker command above | done in one attempt, observed | Check status.error and source hash. Retry failed inputs under corrected content.
API | `python -m pytest tests/test_platform.py -k service` | 401 without credentials, restricted search empty, authorized citation returned, observed | Check token, path, allowlist and readiness.
Graph | `python -m pytest tests/test_platform.py -k graph` | interrupts then rejected on false, observed | Install agents. Reuse thread ID on resume.
Failures | `python -m pytest tests/test_configuration.py tests/test_platform.py tests/test_extensions.py` | rejects changed shapes, bad scopes, invalid settings and missing SDK. Observed when extras installed. | Break on raised ValueError. Inspect chained errors.
Real vectors | FAISS and Qdrant commands | quoted with both and BGE, observed. Local Qdrant warns on payload indexes. | Check SDK, cache and storage permissions.
Stores | `python -m pytest tests/test_stores.py -rs` | local, FAISS, Qdrant and fake Azure exercised. Chroma and pgvector skipped. | Install chroma or pgvector separately. Set VIDEOFAQ_TEST_POSTGRES only for a disposable pgvector database.
Evaluation | `python -m pytest tests/test_evaluation.py` then `python benchmarks/evaluate.py --real --cross-encoder` | gold links and metric arithmetic pass. See [measurements](benchmarks.md). | Check cached weights. Drop model flags for doubles.
Performance | `python benchmarks/scale.py` | 1k/10k/100k complete, BM25 exact first 100% observed | Ensure free scratch space and NumPy + psutil.
Debugging | `videofaq --db demo.db search gateway --explain` | diagnostics on stderr and cue on stdout, observed | Use [RCA](06-debugging-and-rca.md). No persistent trace collector.

## VS Code

Open Run and Debug, select VideoFAQ examples/demo.py. Step over the first ingestion, inspect chunk.segment_ids and watch the second context open a fresh connection. In search.search stop after store.match, compare reciprocal ranks with BM25 and step into _spoken. Set a conditional breakpoint for `segment.segment_id == 2`. Use configurations.py to inspect diagnostics, evaluate.py for the metrics. Keep the Debug Console private.
