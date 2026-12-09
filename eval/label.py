"""Interactive labelling tool for the eval set.

Hand-labelling 43 companies in a JSON file is tedious enough that it does not
get done, and an unlabelled eval set is worthless. This walks them one at a
time, shows the signals that matter, takes a single keypress, and saves after
every answer so it can be abandoned and resumed.

    python -m eval.label            # label the unlabelled ones
    python -m eval.label --all      # revisit everything, including done ones

The labels are YOUR judgement, not the model's. That is the whole point: the
model is scored against you.
"""
import argparse
import json
import sys

from app import config

ICP_PATH = config.CONFIG_DIR / "icp.md"
EVAL_PATH = config.EVAL_DIR / "eval_set.json"


def _bar(value: int, width: int = 18) -> str:
    filled = min(width, value)
    return "#" * filled + "." * (width - filled)


def show(row: dict, index: int, total: int) -> None:
    s = row.get("signals") or {}
    print("\n" + "=" * 66)
    print(f"[{index}/{total}]  {row['company']}   ({row['slug']})")
    print("=" * 66)
    headcount = s.get("employee_count")
    print(f"  employees            {headcount if headcount else 'unknown'}")
    print(f"  open roles (total)   {s.get('total_open_roles', '?')}")
    print(f"  sales roles          {s.get('sales_roles', '?')}"
          f"   {_bar(s.get('sales_roles') or 0)}")
    print(f"  of which SDR/BDR     {s.get('sdr_bdr_roles', '?')}"
          f"   {_bar((s.get('sdr_bdr_roles') or 0) * 3)}")
    print(f"  senior sales hires   {s.get('senior_sales_roles', '?')}")
    print(f"  posted last 30 days  {s.get('sales_roles_posted_30d', '?')}")
    print(f"  sales share          {s.get('sales_to_total_pct', '?')}% of all hiring")
    if row.get("model_said"):
        print(f"\n  (model said: {row['model_said']} - ignore it, label what YOU think)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true",
                        help="revisit rows that already have a label")
    args = parser.parse_args()

    rows = json.loads(EVAL_PATH.read_text(encoding="utf-8"))
    todo = [r for r in rows if args.all or not r.get("label")]
    if not todo:
        done = sum(1 for r in rows if r.get("label"))
        print(f"All {done} rows already labelled. Use --all to revisit.")
        return

    print(__doc__.split("\n\n")[0])
    print(f"\n{len(todo)} to label. Keys: [q]ualify  [r]eject  [s]kip  "
          f"[i] show ICP  [x] save and exit\n")

    for i, row in enumerate(todo, 1):
        while True:
            show(row, i, len(todo))
            choice = input("\n  q / r / s / i / x > ").strip().lower()
            if choice == "i":
                print("\n" + ICP_PATH.read_text(encoding="utf-8"))
                continue
            if choice == "x":
                _save(rows)
                print(f"\nSaved. {_progress(rows)}")
                return
            if choice == "s":
                break
            if choice in ("q", "r"):
                row["label"] = "qualify" if choice == "q" else "reject"
                note = input("  one-line reason (optional) > ").strip()
                if note:
                    row["note"] = note
                    row["label_reason"] = note
                _save(rows)          # save every answer: resumable, crash-safe
                break
            print("  ! press q, r, s, i or x")

    _save(rows)
    print(f"\nDone. {_progress(rows)}")
    print("\nNext:  python -m eval.eval")


def _progress(rows: list[dict]) -> str:
    labelled = [r for r in rows if r.get("label")]
    q = sum(1 for r in labelled if r["label"] == "qualify")
    return (f"{len(labelled)}/{len(rows)} labelled "
            f"({q} qualify, {len(labelled) - q} reject)")


def _save(rows: list[dict]) -> None:
    EVAL_PATH.write_text(json.dumps(rows, indent=2), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nInterrupted - answers so far are saved.")
        sys.exit(0)
