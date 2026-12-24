# Contributing

Use Python 3.11 and a virtual environment. From the repository root, run

```sh
python -m pip install -e ".[dev]"
python -m pytest -q
ruff check .
ruff format --check .
```

Run `ruff format .` to apply formatting. Include a regression test for fixes and document changes to the public API. Keep each pull request focused and describe how you verified it. Use small synthetic inputs and keep the default tests offline.
