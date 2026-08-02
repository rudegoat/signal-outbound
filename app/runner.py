"""End-to-end: collect -> qualify all -> openers for qualified -> CSVs."""
import csv
import json
import logging

from app import config
from app.collector import collect
from app.openers import generate_opener
from app.qualifier import qualify

log = logging.getLogger(__name__)


def run(limit: int | None = None) -> dict:
    signals = collect(limit=limit)
    qualified, rejected, openers = [], [], []
    for company in signals["companies"]:
        verdict = qualify(company)
        row = {**company, "score": verdict.score, "verdict": verdict.verdict,
               "reasoning": verdict.reasoning}
        if verdict.verdict == "qualify":
            qualified.append(row)
            opener = generate_opener(company, verdict.suggested_angle)
            openers.append({"company": company["company"], **opener})
        else:
            rejected.append(row)

    config.OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, rows, fields in [
        ("qualified.csv", qualified,
         ["company", "slug", "score", "sales_roles", "sdr_bdr_roles", "reasoning"]),
        ("openers.csv", openers, ["company", "opener", "flagged"]),
    ]:
        with open(config.OUT_DIR / name, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
    return {"companies": len(signals["companies"]), "qualified": len(qualified),
            "rejected": len(rejected),
            "flagged_openers": sum(1 for o in openers if o["flagged"])}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(json.dumps(run(), indent=2))
