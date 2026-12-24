import sys

from videofaq.cli import main


def test_cli(tmp_path, monkeypatch, capsys):
    def run(*args):
        monkeypatch.setattr(
            sys, "argv", ["videofaq", "--db", str(tmp_path / "collection.db"), *args]
        )
        return main()

    args = ("ingest", "examples/launch.srt", "--video-id", "demo")
    assert run(*args) == 0
    assert run("search", "gateway", "--top-k", "1") == 0
    assert "demo#2 [12.250-17.800s]" in capsys.readouterr().out
    assert run(*args) == 1
    assert "already exists" in capsys.readouterr().err
    assert run("search", "absent") == 0
    assert "No matches" in capsys.readouterr().out
