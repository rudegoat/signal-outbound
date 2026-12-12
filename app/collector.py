"""Signal collector: public ATS job boards, no auth, no scraping.

Buying signal for a sales-engagement vendor: companies actively building an
outbound motion. Three ATS sources cover the market -- Greenhouse and Lever
skew enterprise/scale-up, Ashby skews mid-market startups, which is exactly
our ICP band. config/companies.yaml lists boards to watch; dead or renamed
boards are reported, never fatal.

Beyond raw counts we compute the fields the ICP actually reasons about:
sales-to-total hiring ratio, seniority mix, and how much of the sales
hiring was posted in the last 30 days (a stale req is a much weaker signal
than one opened last week).
"""
import json
import logging
import re
from datetime import datetime, timedelta, timezone

import httpx
import yaml

from app import config

log = logging.getLogger(__name__)

SALES_ROLE_RE = re.compile(
    r"\b(sdr|bdr|sales development|business development rep|account executive"
    r"|account manager|sales manager|sales director|revenue|gtm|go.to.market"
    r"|inside sales|enterprise sales|mid.market|sales engineer|solutions? consultant)\b",
    re.IGNORECASE)
SENIOR_RE = re.compile(r"\b(head|director|vp|vice president|chief|lead|principal|manager)\b",
                       re.IGNORECASE)
SDR_RE = re.compile(r"\b(sdr|bdr|sales development|business development rep)\b", re.IGNORECASE)
RECENT_DAYS = 30


def _parse_ts(value) -> datetime | None:
    """ATS vendors each date differently: ISO strings, epoch millis, or nothing."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc)
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def fetch_greenhouse(slug: str) -> list[dict] | None:
    r = httpx.get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs",
                  timeout=config.HTTP_TIMEOUT)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return [{"title": j.get("title", ""),
             "location": (j.get("location") or {}).get("name", ""),
             "posted": _parse_ts(j.get("updated_at"))}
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
             "location": (j.get("categories") or {}).get("location", "") or "",
             "posted": _parse_ts(j.get("createdAt"))}
            for j in data]


def fetch_ashby(slug: str) -> list[dict] | None:
    r = httpx.get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}",
                  timeout=config.HTTP_TIMEOUT)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    jobs = r.json().get("jobs")
    if not isinstance(jobs, list):
        return None
    return [{"title": j.get("title", ""),
             "location": j.get("location", "") or "",
             "posted": _parse_ts(j.get("publishedAt"))}
            for j in jobs]


FETCHERS = {"greenhouse": fetch_greenhouse, "lever": fetch_lever, "ashby": fetch_ashby}


def summarize(company: str, source: str, slug: str, jobs: list[dict]) -> dict:
    sales = [j for j in jobs if SALES_ROLE_RE.search(j["title"])]
    cutoff = datetime.now(timezone.utc) - timedelta(days=RECENT_DAYS)
    recent_sales = [j for j in sales if j["posted"] and j["posted"] >= cutoff]
    total = len(jobs)
    return {
        "company": company, "source": source, "slug": slug,
        "total_open_roles": total,
        "sales_roles": len(sales),
        "sales_to_total_pct": round(100 * len(sales) / total, 1) if total else 0.0,
        "sdr_bdr_roles": sum(1 for j in sales if SDR_RE.search(j["title"])),
        "senior_sales_roles": sum(1 for j in sales if SENIOR_RE.search(j["title"])),
        "sales_roles_posted_30d": len(recent_sales),
        "sales_titles": sorted({j["title"].strip() for j in sales})[:12],
        "locations": sorted({j["location"] for j in sales if j["location"]})[:6],
    }


def load_boards() -> list[dict]:
    data = yaml.safe_load((config.CONFIG_DIR / "companies.yaml").read_text(encoding="utf-8"))
    return data or []


def board_for_host(host: str) -> dict | None:
    from app.domains import lookup_hosts

    wanted = set(lookup_hosts(host))
    for board in load_boards():
        domain = str(board.get("domain") or "").strip().lower().rstrip(".")
        if domain and domain in wanted:
            return board
    return None


def collect_board(board: dict) -> dict | None:
    """Fetch one public board. None means the board was missing or unreachable."""
    fetcher = FETCHERS.get(board.get("source"))
    if fetcher is None:
        return None
    try:
        jobs = fetcher(board["slug"])
    except httpx.HTTPError as exc:
        log.warning("board %s failed: %s", board.get("slug"), type(exc).__name__)
        return None
    if jobs is None:
        return None
    summary = summarize(board["company"], board["source"], board["slug"], jobs)
    for key in ("employee_count", "industry", "hq"):
        if board.get(key):
            summary[key] = board[key]
    return summary


def collect(limit: int | None = None) -> dict:
    if config.MOCK:
        return json.loads((config.FIXTURES_DIR / "signals.json").read_text(encoding="utf-8"))

    boards = load_boards()
    companies, missing = [], []
    for board in (boards[:limit] if limit else boards):
        fetcher = FETCHERS.get(board["source"])
        if fetcher is None:
            missing.append(board["slug"])
            continue
        try:
            jobs = fetcher(board["slug"])
        except httpx.HTTPError as exc:
            log.warning("board %s failed: %s", board["slug"], exc)
            missing.append(board["slug"])
            continue
        if jobs is None:
            missing.append(board["slug"])
            continue
        summary = summarize(board["company"], board["source"], board["slug"], jobs)
        # firmographics the ICP explicitly reasons about (size band, industry)
        for key in ("employee_count", "industry", "hq"):
            if board.get(key):
                summary[key] = board[key]
        companies.append(summary)

    result = {"collected_at": datetime.now(timezone.utc).isoformat(),
              "companies": companies, "missing_boards": missing}
    try:
        config.OUT_DIR.mkdir(parents=True, exist_ok=True)
        (config.OUT_DIR / "signals.json").write_text(json.dumps(result, indent=2),
                                                     encoding="utf-8")
    except OSError as exc:
        # Serverless filesystems are read-only outside /tmp. The response still returns.
        log.warning("could not persist signals snapshot: %s", type(exc).__name__)
    return result
