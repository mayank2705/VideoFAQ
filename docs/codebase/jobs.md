# Trusted local job queue

[src/videofaq/jobs.py](../../src/videofaq/jobs.py)

IngestionQueue opens its own SQLite database. enqueue records path, digest and ID once. run_one claims a row with UPDATE RETURNING and a lease, validates input, dispatches by suffix, then records completion by owner token. status excludes paths. Expired jobs can be reclaimed. close releases the queue.

**Example**  enqueue launch.srt → integer ID, run_one → done

**Imports**  .api, pathlib, sqlite3, time, uuid. See the [import legend](index.md) for their roles.

**Imported by**  External callers, scripts or tests.

## Breakpoints and signatures

All operations are synchronous except functions explicitly marked async. Pydantic models accept the listed keyword fields plus inherited fields. An omitted return annotation means the type must be inferred. Protocol methods describe requirements on the injected object. Step into its concrete implementation.

Definition | Inputs or fields | Return or bases | Decorators and principal calls
---|---|---|---
[IngestionQueue L11](../../src/videofaq/jobs.py#L11) | `—` | `—` | `—`
[IngestionQueue.__init__ L12](../../src/videofaq/jobs.py#L12) | `self, path: str \| Path` | `None` | `sqlite3.connect, self.db.execute`
[IngestionQueue.enqueue L20](../../src/videofaq/jobs.py#L20) | `self, path: Path, video_id: str` | `int` | `_file_hash, ValueError, self.db.execute, path.is_file, video_id.strip, str, path.resolve`
[IngestionQueue.status L34](../../src/videofaq/jobs.py#L34) | `self, job: int` | `dict` | `dict, KeyError, self.db.execute`
[IngestionQueue.run_one L42](../../src/videofaq/jobs.py#L42) | `self, app: VideoFAQ, *, lease_seconds: float=3600, attempts: int=3` | `bool` | `ValueError, uuid4, self.db.execute, Path, _file_hash, app._store.content_hash, app._index, time, path.suffix.lower, app.ingest_transcript`
[IngestionQueue.close L82](../../src/videofaq/jobs.py#L82) | `self` | `None` | `self.db.close`

## Independent check

Run `python -m pytest tests/test_platform.py -q -rs` from the checkout. Stop on the first executable line of the relevant definition. Inspect arguments, then step over the call and compare the example above. An optional dependency skip leaves that path unverified.

Hashing is linear in bytes. At-least-once delivery may duplicate work if a job outlives its lease. A broker with renewal suits multiple hosts.

**Interview prompt**  What happens after a crash between commit and acknowledgement?
