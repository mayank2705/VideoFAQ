# Rebuilding a collection safely

Back up a quiescent database using sqlite3.Connection.backup. Work on a copy. Opening an older file runs storage._prepare with a writer lock. Version 0 adds missing tables and columns. Version 1 rebuilds FTS5 from chunks to preserve Unicode marks. Both reach schema 2. Unknown future versions fail closed. Previous versions cannot safely write upgraded databases.

```python
import sqlite3
from contextlib import closing
from videofaq import VideoFAQ, FastEmbedder, ChunkSettings

with (
    closing(sqlite3.connect("demo.db")) as old,
    closing(sqlite3.connect("trial.db")) as new,
):
    old.backup(new)
with VideoFAQ(
    "trial.db", embedder=FastEmbedder(), chunking=ChunkSettings(context_window=0)
) as app:
    print(app.plan_reindex())
    app.reindex(lambda video, done, total: print(video, done, total))
    print(app.get_index_info(), app.search("payment", explain=True).diagnostics)
```

Change | Required action
---|---
query limits, weights or threshold | none
reranker, selector or prompt | replace provider/settings. Re-evaluate quality.
SQLite ↔ FAISS | reuse durable vectors. Rebuild in-memory index on demand.
chunk settings, custom group version, context or semantic boundary model | reindex from cues. Context-only change conservatively rebuilds both levels.
model, revision, dimensions or normalization | sync for ordinary chunks or reindex for semantic chunking. Assign a distinct revision for changed dimension.
speech provider, model, language or word timing | ingest original media with replace=True. Reindex cannot recreate lost audio information.
external backend | fresh namespace and sync. Previous store retains copies. Independently verify and remove obsolete data under your retention policy.

`plan_reindex` compares stored metadata, including source configuration where known. Custom callbacks require meaningful version labels. Legacy data may have unknown settings. `get_index_info` reports content hash, backend kind, collection generation and per-video details. Index completion is a marker, not a live remote health check.

Local reindex holds one transaction across all selected videos. An exception from embedding or progress rolls back everything. Progress is provisional until return. Retry from the start. Keep the old copy until checks pass, then switch the application path. Do not run an embedding-free rebuild if you want to retain vectors. For remote indexes atomic rebuild is rejected. Use a second database and fresh external collection, ingest independently, compare coverage and switch routing. Preserve previous pair for rollback. Partial uploads retry via sync. No distributed transaction or automatic cross-store cleanup. `pytest tests/test_platform.py -k "schema or reindex"` verifies migration and cancellation.
