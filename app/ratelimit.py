"""Rate limits for live demo runs.

A shared access key must not be able to drain the Anthropic account.
Defaults are 5 runs per IP per hour and 40 runs per day across every visitor.
DEMO_RATE_PER_HOUR and DEMO_DAILY_CAP override them.

Storage: when UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN are set,
counters live in Upstash Redis (REST). Otherwise counters are in-memory.
On serverless, in-memory counters are per instance, so the real ceiling is
the limit times the number of warm instances. That is enough to stop a
stuck script. It is not a global lock until Upstash is configured.
"""
import logging
import os
import time
from threading import Lock

import httpx

from app import config

log = logging.getLogger(__name__)

DEMO_RATE_PER_HOUR = config.DEMO_RATE_PER_HOUR
DEMO_DAILY_CAP = config.DEMO_DAILY_CAP
# Visitor-supplied provider keys. The owner is not paying, so the cap is looser
# and the shared daily ceiling is not charged.
OWN_KEY_RATE_PER_HOUR = 20

_ip_counts: dict[str, tuple[str, int]] = {}
_own_ip_counts: dict[str, tuple[str, int]] = {}
_day_count = {"day": "", "n": 0}
_lock = Lock()


class RateLimited(Exception):
    def __init__(self, retry_after: int, scope: str, *, own_key: bool = False):
        self.retry_after = max(1, int(retry_after))
        self.scope = scope
        self.own_key = own_key
        if scope == "daily":
            message = (
                "This demo has hit its daily cap on live runs, so new runs are paused. "
                "Sample results stay available and do not use a key."
            )
        elif own_key:
            message = (
                "Too many runs with your own key from this network in the last hour "
                "(20 per hour). Sample results stay available and do not use a key."
            )
        else:
            message = (
                "Too many live runs from this network in the last hour. "
                "Sample results stay available and do not use a key."
            )
        super().__init__(message)


def reset() -> None:
    """Clear in-memory counters. Tests use this; a new process starts clean too."""
    with _lock:
        _ip_counts.clear()
        _own_ip_counts.clear()
        _day_count["day"] = ""
        _day_count["n"] = 0


def _seconds_until_next_hour() -> int:
    return int(3600 - (time.time() % 3600)) + 1


def _seconds_until_next_day() -> int:
    return int(86400 - (time.time() % 86400)) + 1


def _hour_key() -> str:
    return time.strftime("%Y%m%d%H", time.gmtime())


def _day_key() -> str:
    return time.strftime("%Y%m%d", time.gmtime())


def upstash_configured() -> bool:
    return bool(os.getenv("UPSTASH_REDIS_REST_URL", "").strip()
                and os.getenv("UPSTASH_REDIS_REST_TOKEN", "").strip())


def _upstash_counts(ip_key: str, day_key: str) -> tuple[int, int]:
    base = os.environ["UPSTASH_REDIS_REST_URL"].strip().rstrip("/")
    token = os.environ["UPSTASH_REDIS_REST_TOKEN"].strip()
    commands = [
        ["INCR", ip_key],
        ["EXPIRE", ip_key, 7200],
        ["INCR", day_key],
        ["EXPIRE", day_key, 172800],
    ]
    resp = httpx.post(
        f"{base}/pipeline",
        headers={"Authorization": f"Bearer {token}"},
        json=commands,
        timeout=5.0,
    )
    resp.raise_for_status()
    data = resp.json()
    ip_count = int(data[0]["result"] if isinstance(data[0], dict) else data[0])
    day_count = int(data[2]["result"] if isinstance(data[2], dict) else data[2])
    return ip_count, day_count


def _safe_id(client_id: str) -> str:
    return "".join(ch for ch in client_id if ch.isalnum() or ch in ".:-")[:80] or "unknown"


def _memory_check(client_id: str) -> None:
    hour = _hour_key()
    day = _day_key()
    with _lock:
        if _day_count["day"] != day:
            _day_count["day"] = day
            _day_count["n"] = 0
        if _day_count["n"] >= DEMO_DAILY_CAP:
            raise RateLimited(_seconds_until_next_day(), "daily")
        stamp, count = _ip_counts.get(client_id, (hour, 0))
        if stamp != hour:
            stamp, count = hour, 0
        if count >= DEMO_RATE_PER_HOUR:
            raise RateLimited(_seconds_until_next_hour(), "hour")
        _ip_counts[client_id] = (stamp, count + 1)
        _day_count["n"] += 1


def _memory_own(client_id: str) -> None:
    """Hourly cap only. Does not touch the owner's shared daily counter."""
    hour = _hour_key()
    with _lock:
        stamp, count = _own_ip_counts.get(client_id, (hour, 0))
        if stamp != hour:
            stamp, count = hour, 0
        if count >= OWN_KEY_RATE_PER_HOUR:
            raise RateLimited(_seconds_until_next_hour(), "hour", own_key=True)
        _own_ip_counts[client_id] = (stamp, count + 1)


def _upstash_hourly(ip_key: str) -> int:
    base = os.environ["UPSTASH_REDIS_REST_URL"].strip().rstrip("/")
    token = os.environ["UPSTASH_REDIS_REST_TOKEN"].strip()
    commands = [
        ["INCR", ip_key],
        ["EXPIRE", ip_key, 7200],
    ]
    resp = httpx.post(
        f"{base}/pipeline",
        headers={"Authorization": f"Bearer {token}"},
        json=commands,
        timeout=5.0,
    )
    resp.raise_for_status()
    data = resp.json()
    return int(data[0]["result"] if isinstance(data[0], dict) else data[0])


def check(client_id: str, *, own_key: bool = False) -> None:
    """Raise RateLimited when this IP is over its cap.

    own_key uses 20 runs an hour and does not consume the owner's daily cap.
    """
    if own_key:
        if upstash_configured():
            safe = _safe_id(client_id)
            try:
                ip_count = _upstash_hourly(f"so:own:h:{safe}:{_hour_key()}")
            except httpx.HTTPError:
                log.warning("upstash rate limit unreachable; using in-memory counters")
                _memory_own(client_id)
                return
            if ip_count > OWN_KEY_RATE_PER_HOUR:
                raise RateLimited(_seconds_until_next_hour(), "hour", own_key=True)
            return
        _memory_own(client_id)
        return
    if upstash_configured():
        hour = _hour_key()
        day = _day_key()
        safe = _safe_id(client_id)
        try:
            ip_count, day_count = _upstash_counts(f"so:h:{safe}:{hour}", f"so:d:{day}")
        except httpx.HTTPError:
            log.warning("upstash rate limit unreachable; using in-memory counters")
            _memory_check(client_id)
            return
        if day_count > DEMO_DAILY_CAP:
            raise RateLimited(_seconds_until_next_day(), "daily")
        if ip_count > DEMO_RATE_PER_HOUR:
            raise RateLimited(_seconds_until_next_hour(), "hour")
        return
    _memory_check(client_id)


def client_id_from(request) -> str:
    """Prefer the real client IP behind Vercel's proxy."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return getattr(getattr(request, "client", None), "host", "") or "unknown"
