import pytest

from app.domains import lookup_hosts, normalize_domain


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("tailscale.com", "https://tailscale.com"),
        ("  TAILSCALE.COM  ", "https://tailscale.com"),
        ("www.contenttorque.com", "https://www.contenttorque.com"),
        ("WWW.TAILSCALE.COM", "https://www.tailscale.com"),
        ("https://www.tailscale.com/careers/jobs?x=1#open", "https://www.tailscale.com"),
        ("http://tailscale.com/a", "https://tailscale.com"),
        ("https://tailscale.com:443/jobs", "https://tailscale.com"),
        ("tailscale.com.", "https://tailscale.com"),
    ],
)
def test_normalize_accepts_domains_and_urls(raw, expected):
    assert normalize_domain(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "not a domain",
        "hello",
        "tailscale",
        "ftp://tailscale.com",
        "javascript:alert(1)",
        "https://",
        "http://",
        "//tailscale.com",
        "https://user:pass@tailscale.com/jobs",
        "user:pass@tailscale.com",
    ],
)
def test_normalize_rejects_non_domains(raw):
    assert normalize_domain(raw) is None


def test_lookup_hosts_pairs_www_and_apex():
    assert lookup_hosts("www.tailscale.com") == ["www.tailscale.com", "tailscale.com"]
    assert lookup_hosts("tailscale.com") == ["tailscale.com", "www.tailscale.com"]
