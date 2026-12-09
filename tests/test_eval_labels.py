"""Hand labels are complete, independent of the model, and scored exactly."""
import json

from app import config
from eval.eval import evaluate_committed


def _rows():
    return json.loads((config.EVAL_DIR / "eval_set.json").read_text(encoding="utf-8"))


def test_every_company_has_a_hand_label_and_a_reason():
    rows = _rows()
    assert len(rows) == 43
    assert len({row["slug"] for row in rows}) == 43
    for row in rows:
        assert row["label"] in ("qualify", "reject")
        assert row["label_reason"].strip()
        assert len(row["label_reason"]) > 40


def test_labels_are_not_a_copy_of_the_model():
    rows = _rows()
    assert any(row["label"] != row["model_said"] for row in rows)


def test_committed_verdicts_score_exactly():
    result = evaluate_committed()
    assert result["n"] == 43
    assert result["label_yes"] == 26
    assert result["label_no"] == 17
    assert result["correct"] == 23
    assert result["confusion"] == {"tp": 6, "fp": 0, "fn": 20, "tn": 17}
    assert result["accuracy"] == 23 / 43
    assert result["precision"] == 6 / 6
    assert result["recall"] == 6 / 26
    misses = {miss["company"] for miss in result["misses"]}
    assert len(misses) == 20
    assert "Greenhouse" in misses
    assert "Tailscale" not in misses
    assert "Community Health Systems" not in misses


def test_history_and_readme_quote_the_exact_counts():
    history = (config.EVAL_DIR / "history.md").read_text(encoding="utf-8")
    readme = (config.ROOT / "README.md").read_text(encoding="utf-8")
    note = "Labels hand-assigned against the written ICP by a reviewer, n=43, demo data."
    for text in (history, readme):
        assert note in text
        assert "23/43" in text
        assert "6/6" in text
        assert "6/26" in text
    commit = history.split("- commit: ", 1)[1].splitlines()[0].strip()
    assert len(commit) == 40 and all(c in "0123456789abcdef" for c in commit)
    for company in ("Greenhouse", "Remote", "Flexport", "Vanta"):
        assert company in history
