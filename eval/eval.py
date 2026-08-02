"""Eval harness: score the qualifier against hand-labeled ground truth.

eval_set.json holds human labels ({slug, label: qualify|reject, note}).
Unlabeled entries (label: null) are skipped. Results append to history.md
with the prompt version, so prompt iterations have a visible scoreboard.
Run: python -m eval.eval
"""
import json
from datetime import datetime, timezone

from app import config
from app.collector import collect
from app.qualifier import PROMPT_VERSION, qualify


def load_eval_set() -> list[dict]:
    return json.loads((config.EVAL_DIR / "eval_set.json").read_text(encoding="utf-8"))


def score(predictions: dict[str, str], labels: dict[str, str]) -> dict:
    tp = sum(1 for s, l in labels.items() if l == "qualify" and predictions.get(s) == "qualify")
    fp = sum(1 for s, l in labels.items() if l == "reject" and predictions.get(s) == "qualify")
    fn = sum(1 for s, l in labels.items() if l == "qualify" and predictions.get(s) == "reject")
    tn = sum(1 for s, l in labels.items() if l == "reject" and predictions.get(s) == "reject")
    total = tp + fp + fn + tn
    return {
        "n": total,
        "accuracy": (tp + tn) / total if total else 0,
        "precision": tp / (tp + fp) if tp + fp else 0,
        "recall": tp / (tp + fn) if tp + fn else 0,
        "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
    }


def run_eval() -> dict:
    labeled = {e["slug"]: e["label"] for e in load_eval_set() if e.get("label")}
    if not labeled:
        return {"error": "no labeled entries in eval_set.json yet — label some first"}

    signals = {c["slug"]: c for c in collect()["companies"]}
    predictions, misses = {}, []
    for slug, label in labeled.items():
        if slug not in signals:
            continue
        verdict = qualify(signals[slug])
        predictions[slug] = verdict.verdict
        if verdict.verdict != label:
            misses.append({"slug": slug, "expected": label, "got": verdict.verdict,
                           "reasoning": verdict.reasoning})

    result = {**score(predictions, {s: l for s, l in labeled.items() if s in predictions}),
              "prompt_version": PROMPT_VERSION, "misses": misses}

    history = config.EVAL_DIR / "history.md"
    line = (f"| {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')} "
            f"| {PROMPT_VERSION} | {result['n']} | {result['accuracy']:.0%} "
            f"| {result['precision']:.0%} | {result['recall']:.0%} |\n")
    if not history.exists():
        history.write_text("# Qualifier eval history\n\n"
                           "| when (UTC) | prompt | n | accuracy | precision | recall |\n"
                           "|---|---|---|---|---|---|\n", encoding="utf-8")
    with open(history, "a", encoding="utf-8") as f:
        f.write(line)
    return result


if __name__ == "__main__":
    print(json.dumps(run_eval(), indent=2))
