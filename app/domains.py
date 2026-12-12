"""Normalize a company website field to https://host.

Bare domains, www hosts, and full URLs are accepted. Paths, queries, and
fragments are removed. The result is None only when the input is not a
domain or an http(s) URL.
"""
import re
from urllib.parse import urlparse

_HOST = re.compile(r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def normalize_domain(raw: str) -> str | None:
    """Return https://host, or None when the text is not a domain or URL."""
    text = (raw or "").strip()
    if not text or len(text) > 500 or any(ch.isspace() for ch in text):
        return None
    if "\\" in text or text.startswith("//"):
        return None
    candidate = text if "://" in text else "https://" + text
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"}:
        return None
    if parsed.username or parsed.password:
        return None
    host = (parsed.hostname or "").lower().rstrip(".")
    if not host or len(host) > 253 or not _HOST.fullmatch(host):
        return None
    return f"https://{host}"


def lookup_hosts(host: str) -> list[str]:
    """Host plus its www / apex pair, so either form matches the watchlist."""
    host = (host or "").lower().rstrip(".")
    if not host:
        return []
    if host.startswith("www."):
        return [host, host[4:]]
    return [host, "www." + host]
