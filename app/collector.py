"""Signal collector: public job-board APIs, no auth, no scraping.

Buying signal for a sales-engagement vendor: companies actively hiring
sales roles. Greenhouse and Lever both expose public JSON for any company
that uses them -- config/companies.yaml lists board slugs to watch.
Dead/missing boards are recorded, not fatal.
"""
import json
import logging
import re
from datetime import datetime, timezone

import httpx
import yaml

from app import config

log = logging.getLogger(__name__)

SALES_ROLE_RE = re.compile(
    r"\b(sdr|bdr|sales development|business development rep|account executive"
    r"|account manager|sales manager|sales director|revenue|gtm|go.to.market"
    r"|inside sales|enterprise sales|mid.market|sales engineer|solutions? consultant)\b",
    re.IGNORECASE)
SENIOR_RE = re.compile(r"\b(head|director|vp|vice president|lead|principal|manager)\b",
                       re.IGNORECASE)


def fetch_greenhouse(slug: str) -> list[dict] | None:
    r = httpx.get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs",
                  timeout=config.HTTP_TIMEOUT)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return [{"title": j["title"],
             "location": (j.get("location") or {}).get("name", "")}
            for j in r.json().get("jobs", [])]


def fetch_lever(slug: str) -> list[dict] | None:
    r = httpx.get(f"https://api.lever.co/v0/postings/{slug}?mode=json",
                  timeout=config.HTTP_TIMEOUT)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    data = r.json()
    if not isinstance(data, list):
        return None
    return [{"title": j.get("text", ""),
             "location": (j.get("categories") or {}).get("location", "") or ""}
            for j in data]


def summarize(company: str, source: str, slug: str, jobs: list[dict]) -> dict:
    sales = [j for j in jobs if SALES_ROLE_RE.search(j["title"])]
    return {
        "company": company, "source": source, "slug": slug,
        "total_open_roles": len(jobs),
        "sales_roles": len(sales),
        "sales_titles": sorted({j["title"] for j in sales})[:12],
        "senior_sales_roles": sum(1 for j in sales if SENIOR_RE.search(j["title"])),
        "sdr_bdr_roles": sum(1 for j in sales
                             if re.search(r"\b(sdr|bdr|sales development)\b",
                                          j["title"], re.IGNORECASE)),
        "locations": sorted({j["location"] for j in sales if j["location"]})[:6],
    }


def collect(limit: int | None = None) -> dict:
    if config.MOCK:
        return json.loads((config.FIXTURES_DIR / "signals.json").read_text(encoding="utf-8"))

    boards = yaml.safe_load((config.CONFIG_DIR / "companies.yaml").read_text(encoding="utf-8"))
    companies, missing = [], []
    for board in boards[:limit] if limit else boards:
        fetcher = fetch_greenhouse if board["source"] == "greenhouse" else fetch_lever
        try:
            jobs = fetcher(board["slug"])
        except httpx.HTTPError as exc:
            log.warning("board %s failed: %s", board["slug"], exc)
            missing.append(board["slug"])
            continue
        if jobs is None:
            missing.append(board["slug"])
            continue
        companies.append(summarize(board["company"], board["source"], board["slug"], jobs))
    result = {"collected_at": datetime.now(timezone.utc).isoformat(),
              "companies": companies, "missing_boards": missing}
    config.OUT_DIR.mkdir(parents=True, exist_ok=True)
    (config.OUT_DIR / "signals.json").write_text(json.dumps(result, indent=2),
                                                 encoding="utf-8")
    return result
