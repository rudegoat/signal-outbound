from datetime import datetime, timedelta, timezone

from app.collector import SALES_ROLE_RE, _parse_ts, summarize


def test_sales_role_regex():
    assert SALES_ROLE_RE.search("Sales Development Representative (SDR)")
    assert SALES_ROLE_RE.search("Enterprise Account Executive")
    assert SALES_ROLE_RE.search("Head of Revenue Operations")
    assert not SALES_ROLE_RE.search("Software Engineer, Backend")
    assert not SALES_ROLE_RE.search("Product Designer")


def test_summarize_counts():
    now = datetime.now(timezone.utc)
    old = now - timedelta(days=120)
    jobs = [
        {"title": "SDR", "location": "NYC", "posted": now},
        {"title": "Sales Development Representative", "location": "Remote", "posted": now},
        {"title": "Account Executive, Mid-Market", "location": "NYC", "posted": old},
        {"title": "Sales Manager", "location": "", "posted": None},
        {"title": "Backend Engineer", "location": "Berlin", "posted": now},
    ]
    s = summarize("Acme", "greenhouse", "acme", jobs)
    assert s["total_open_roles"] == 5
    assert s["sales_roles"] == 4
    assert s["sdr_bdr_roles"] == 2
    assert s["senior_sales_roles"] == 1
    assert s["sales_roles_posted_30d"] == 2      # stale and undated reqs excluded
    assert s["sales_to_total_pct"] == 80.0
    assert "NYC" in s["locations"] and "Berlin" not in s["locations"]


def test_parse_ts_handles_each_vendor_format():
    assert _parse_ts("2026-07-01T12:00:00Z").year == 2026      # greenhouse/ashby ISO
    assert _parse_ts(1751371200000).year == 2025               # lever epoch millis
    assert _parse_ts(None) is None and _parse_ts("") is None


def test_mock_collect_uses_fixture(monkeypatch):
    from app import config, collector
    monkeypatch.setattr(config, "MOCK", True)
    result = collector.collect()
    assert len(result["companies"]) >= 20
    assert all("sales_roles" in c for c in result["companies"])
