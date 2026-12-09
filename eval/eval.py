"""Eval harness: score the qualifier against hand-labeled ground truth.

eval_set.json holds human labels ({slug, label: qualify|reject, label_reason}).
By default this scores the committed verdicts in fixtures/verdicts.json, which
is also what qualify() returns when MOCK=true. Pass --live to call qualify().

Results are written to eval/history.md with the date and the current commit.
Run: python -m eval.eval
"""
import argparse
import json
import subprocess
from datetime import datetime, timezone

from app import config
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


def committed_predictions() -> dict[str, str]:
    verdicts = json.loads((config.FIXTURES_DIR / "verdicts.json").read_text(encoding="utf-8"))
    return {slug: row["verdict"] for slug, row in verdicts.items()}


def committed_reasoning() -> dict[str, str]:
    verdicts = json.loads((config.FIXTURES_DIR / "verdicts.json").read_text(encoding="utf-8"))
    return {slug: row.get("reasoning", "") for slug, row in verdicts.items()}


def current_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=config.ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError, OSError):
        return "unknown"


def evaluate(predictions: dict[str, str], rows: list[dict] | None = None,
             reasoning: dict[str, str] | None = None) -> dict:
    """Score labels against predictions. Counts are exact; nothing is rounded."""
    rows = rows if rows is not None else load_eval_set()
    reasoning = reasoning or {}
    labels = {}
    for row in rows:
        if row.get("label") in ("qualify", "reject"):
            labels[row["slug"]] = row["label"]
    comparable = {slug: label for slug, label in labels.items() if slug in predictions}
    result = score(predictions, comparable)
    misses = []
    for row in rows:
        slug = row["slug"]
        label = labels.get(slug)
        got = predictions.get(slug)
        if label is None or got is None or got == label:
            continue
        misses.append({
            "slug": slug,
            "company": row.get("company", slug),
            "expected": label,
            "got": got,
            "label_reason": row.get("label_reason") or row.get("note") or "",
            "reasoning": reasoning.get(slug, ""),
        })
    misses.sort(key=lambda item: item["company"].lower())
    result.update({
        "prompt_version": PROMPT_VERSION,
        "label_yes": sum(1 for label in labels.values() if label == "qualify"),
        "label_no": sum(1 for label in labels.values() if label == "reject"),
        "misses": misses,
        "correct": result["confusion"]["tp"] + result["confusion"]["tn"],
    })
    return result


def evaluate_committed() -> dict:
    return evaluate(committed_predictions(), reasoning=committed_reasoning())


def _ratio(numerator: int, denominator: int) -> str:
    """Exact fraction. No rounded percentage."""
    if denominator == 0:
        return "n/a"
    return f"{numerator}/{denominator}"


def render_history(result: dict, when: str, commit: str) -> str:
    matrix = result["confusion"]
    tp, fp, fn, tn = matrix["tp"], matrix["fp"], matrix["fn"], matrix["tn"]
    lines = [
        "# Qualifier eval history",
        "",
        "Labels hand-assigned against the written ICP by a reviewer, n=43, demo data.",
        "Predictions are the committed qualifier verdicts in `fixtures/verdicts.json` "
        f"(prompt `{result['prompt_version']}`). `MOCK=true` runs of `qualify()` read that same file.",
        "Figures below are exact counts. They are not rounded.",
        "",
        f"- date (UTC): {when}",
        f"- commit: {commit}",
        f"- n: {result['n']}",
        f"- reviewer qualify (yes): {result['label_yes']}",
        f"- reviewer reject (no): {result['label_no']}",
        f"- accuracy: {_ratio(result['correct'], result['n'])}",
        f"- precision: {_ratio(tp, tp + fp)}",
        f"- recall: {_ratio(tp, tp + fn)}",
        "",
        "Confusion matrix. Rows are the reviewer's label. Columns are the committed verdict.",
        "",
        "| | pred qualify | pred reject |",
        "|---|---|---|",
        f"| label qualify | {tp} | {fn} |",
        f"| label reject | {fp} | {tn} |",
        "",
        f"True positives (both qualify): {tp}. False positives: {fp}. "
        f"False negatives: {fn}. True negatives: {tn}.",
        "",
        "## Misses",
        "",
        "The committed verdict disagreed with the hand label. "
        "The label reason is the reviewer's, from the ICP and the snapshot only.",
        "",
    ]
    if not result["misses"]:
        lines.append("None.")
    for miss in result["misses"]:
        lines.append(f"### {miss['company']} (`{miss['slug']}`)")
        lines.append("")
        lines.append(f"- label: {miss['expected']}")
        lines.append(f"- committed verdict: {miss['got']}")
        lines.append(f"- label reason: {miss['label_reason']}")
        if miss["reasoning"]:
            lines.append(f"- verdict reasoning: {miss['reasoning']}")
        lines.append("")
    lines.extend([
        "## Boundary calls",
        "",
        "These labels are the reviewer's call. A second pass could flip them. "
        "They are included so the accuracy number is not cleaner than the ICP.",
        "",
        "- AlphaSense, Fivetran, and Remote are rejected because their boards have "
        "200 or more open roles across multiple countries (the ICP's \"hundreds of "
        "open roles across many regions\"). AlphaSense is 210 with 5 SDR/BDR roles, "
        "Fivetran is exactly 200 with 1 SDR/BDR role, and Remote is 215 with 15 "
        "SDR/BDR roles. A smaller board with the same sales mix would qualify.",
        "- Flexport is rejected because the snapshot industry is truck transportation, "
        "not B2B software, despite 13 SDR/BDR roles.",
        "- Xometry is rejected for 227 open roles and for marketplace/supplier sales "
        "titles. Industry is blank.",
        "- Grafana Labs is qualified at 142 open roles across several countries. "
        "142 is below \"hundreds\", so the enterprise reject does not fire.",
        "- Kong is qualified (93 open roles, 1 SDR/BDR) even though the visible "
        "titles are enterprise AEs in several countries.",
        "- Pigment, Profound, and Postman are qualified with no SDR/BDR role, on "
        "2+ sales roles plus senior sales hires. Postman's industry is blank.",
        "- Delinea is qualified, but many visible titles are account managers and "
        "channel roles, and the snapshot headcount (68) sits next to 63 openings.",
        "- Mercury (ratio 8.8%) and Pleo are qualified on SDR/AE seats. Their "
        "snapshot industry is financial services, not software.",
        "- Airlock Digital, Hightouch, Amplitude, Justworks, Outreach, Sanity, and "
        "Tailscale have no industry in the snapshot. They are labeled from the "
        "role mix. Nothing on those boards is merchant ops.",
        "",
    ])
    return "\n".join(lines)


def run_eval(source: str = "committed", write: bool = True,
             when: str | None = None, commit: str | None = None) -> dict:
    if source == "committed":
        result = evaluate_committed()
    elif source == "live":
        from app.collector import collect
        rows = load_eval_set()
        signals = {company["slug"]: company for company in collect()["companies"]}
        predictions = {}
        reasoning = {}
        for row in rows:
            slug = row["slug"]
            if slug not in signals or row.get("label") not in ("qualify", "reject"):
                continue
            verdict = qualify(signals[slug])
            predictions[slug] = verdict.verdict
            reasoning[slug] = verdict.reasoning
        result = evaluate(predictions, rows, reasoning)
    else:
        raise ValueError(f"unknown eval source {source!r}")

    result["source"] = source
    if write:
        stamp = when or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
        sha = commit or current_commit()
        text = render_history(result, stamp, sha)
        (config.EVAL_DIR / "history.md").write_text(text, encoding="utf-8")
        result["history"] = str(config.EVAL_DIR / "history.md")
        result["commit"] = sha
        result["when"] = stamp
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Score hand labels against qualifier verdicts.")
    parser.add_argument("--live", action="store_true",
                        help="call qualify() instead of fixtures/verdicts.json")
    parser.add_argument("--no-write", action="store_true",
                        help="print the score without writing eval/history.md")
    args = parser.parse_args()
    result = run_eval(source="live" if args.live else "committed", write=not args.no_write)
    printable = {key: value for key, value in result.items() if key != "misses"}
    printable["misses"] = [
        {"company": miss["company"], "expected": miss["expected"], "got": miss["got"]}
        for miss in result["misses"]
    ]
    print(json.dumps(printable, indent=2))


if __name__ == "__main__":
    main()
