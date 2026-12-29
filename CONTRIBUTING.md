# Contributing

Use Python 3.11 and a virtual environment. From the repository root, run

```sh
python -m pip install -e ".[dev]"
python -m pytest -q
ruff check .
ruff format --check .
```

See [manual verification](docs/05-manual-testing-guide.md) and [benchmarks](docs/benchmarks.md). Keep development and evaluation questions separate. Record human review of any new gold evidence and distinguish offline doubles from trained models.

Run `ruff format .` to apply formatting. Include a regression test for fixes and document changes to the public API. Keep each pull request focused and describe how you verified it. Use small synthetic inputs and keep the default tests offline.

Tests for a vector store run when its extra is installed. PostgreSQL also needs `VIDEOFAQ_TEST_POSTGRES`, a connection string to a disposable database with pgvector. After changing search, run `python benchmarks/run.py`, and again with `--semantic`, and report both results.
