from app.collector import SALES_ROLE_RE, summarize


def test_sales_role_regex():
    assert SALES_ROLE_RE.search("Sales Development Representative (SDR)")
    assert SALES_ROLE_RE.search("Enterprise Account Executive")
    assert SALES_ROLE_RE.search("Head of Revenue Operations")
    assert not SALES_ROLE_RE.search("Software Engineer, Backend")
    assert not SALES_ROLE_RE.search("Product Designer")


def test_summarize_counts():
    jobs = [
        {"title": "SDR", "location": "NYC"},
        {"title": "Sales Development Representative", "location": "Remote"},
        {"title": "Account Executive, Mid-Market", "location": "NYC"},
        {"title": "Sales Manager", "location": ""},
        {"title": "Backend Engineer", "location": "Berlin"},
    ]
    s = summarize("Acme", "greenhouse", "acme", jobs)
    assert s["total_open_roles"] == 5
    assert s["sales_roles"] == 4
    assert s["sdr_bdr_roles"] == 2
    assert s["senior_sales_roles"] == 1
    assert "NYC" in s["locations"] and "Berlin" not in s["locations"]


def test_mock_collect_uses_fixture(monkeypatch):
    from app import config, collector
    monkeypatch.setattr(config, "MOCK", True)
    result = collector.collect()
    assert len(result["companies"]) >= 20
    assert all("sales_roles" in c for c in result["companies"])
