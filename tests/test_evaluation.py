import json
from pathlib import Path

import pytest

from benchmarks.evaluate import iou, labels, rank_metrics


def test_evidence_links():
    dev = json.loads(Path("benchmarks/english.json").read_text(encoding="utf8"))
    cases = list(labels())
    assert len(dev["questions"]) + len(cases) >= 100
    for kind, question, gold, previous in cases:
        assert question
        assert bool(previous) == (kind == "multi-turn")
        assert bool(gold) == (kind not in ("unanswerable", "missing"))
        for cue in gold:
            assert cue.video_id not in dev["videos"]
            assert cue.text and cue.start_time < cue.end_time


def test_metrics():
    cue = next(labels())[2][0]
    assert iou(cue, cue) == 1
    miss = cue.model_copy(update={"video_id": "other"})
    stats = rank_metrics([miss, cue, cue], [cue], 3)
    assert stats["precision"] == pytest.approx(1 / 3)
    assert stats["mrr"] == 0.5 and stats["hit"] == stats["recall"] == 1
    assert stats["ndcg"] == pytest.approx(0.63092975)
    assert stats["iou"] == 0
