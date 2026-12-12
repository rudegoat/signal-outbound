"""Public demo polish: honest page, key field, HTML 404s, docs hidden by default."""
import importlib

from fastapi.testclient import TestClient

import app.config as config
import app.main as web
import app.ratelimit as ratelimit

BROWSER = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Sec-Fetch-Dest": "document",
}


def _reload_web():
    importlib.reload(config)
    return importlib.reload(web)


def test_homepage_states_the_demo_result_and_drops_the_prompt():
    page = TestClient(web.app).get("/").text
    assert "Qualifies companies hiring sales teams" in page
    assert "6 of 43" in page
    assert "29 distinct scores" in page
    assert "0–82" in page
    assert 'id="access-key"' in page
    assert 'id="anthropic-key"' in page
    assert "Use your own keys" in page
    assert "Remember on this device" in page
    assert 'type="text"' in page and 'inputmode="url"' in page
    assert 'type="url"' not in page
    assert 'id="try-live"' in page
    assert 'id="tab-live"' in page and 'aria-selected="true"' in page
    assert page.index('id="tab-live"') < page.index('id="tab-sample"')
    assert "console.anthropic.com/settings/keys" in page
    assert "never stored server-side or logged" in page
    assert "issued by Suraj" in page
    assert "mailto:surajsantlaniwork@gmail.com" in page
    assert "That access key was rejected" in page
    assert "prompt(" not in page
    assert "Access key missing or invalid" not in page
    assert "production" not in page.lower()
    assert "real, live data" not in page.lower()
    assert "gtm_demo_key" in page
    assert "Labels hand-assigned against the written ICP by a reviewer, n=43, demo data." in page
    assert "accuracy 23/43" in page
    assert "precision 6/6" in page
    assert "recall 6/26" in page
    assert "false negative 20" in page
    assert "still empty" not in page
    assert "Real run on 12 December 2026" in page
    assert "Real run on 2 August 2026" in page
    for company in ("Greenhouse", "Vanta", "Abnormal Security", "Pleo"):
        assert company in page


def test_known_routes_stay_json_for_browsers():
    client = TestClient(web.app)
    health = client.get("/health", headers=BROWSER)
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    signals = client.get("/signals", headers={"Accept": "text/html"})
    assert signals.status_code == 200
    assert signals.headers["content-type"].startswith("application/json")
    assert len(signals.json()["companies"]) >= 20


def test_unknown_browser_route_is_html_and_api_clients_get_json():
    client = TestClient(web.app)
    browser = client.get("/not-a-page", headers=BROWSER)
    assert browser.status_code == 404
    assert "text/html" in browser.headers["content-type"]
    assert "Page not found" in browser.text
    assert 'href="/"' in browser.text
    assert "detail" not in browser.text

    api = client.get("/not-a-page", headers={"Accept": "application/json"})
    assert api.status_code == 404
    assert api.json() == {"detail": "Not Found"}

    curl = client.get("/not-a-page", headers={"Accept": "*/*"})
    assert curl.status_code == 404
    assert curl.json() == {"detail": "Not Found"}


def test_401_stays_json_and_429_keeps_retry_after(monkeypatch):
    monkeypatch.setattr(config, "WEBHOOK_SECRET", "expected")
    client = TestClient(web.app)
    denied = client.post(
        "/qualify",
        json={"signals": {}},
        headers={"Accept": "text/html", "X-Webhook-Secret": "nope"},
    )
    assert denied.status_code == 401
    assert denied.json() == {"detail": "invalid access key"}
    assert "text/html" not in denied.headers["content-type"]

    monkeypatch.setattr(web, "client_id_from", lambda request: "tester")
    monkeypatch.setattr(ratelimit, "DEMO_RATE_PER_HOUR", 1)
    monkeypatch.setattr(ratelimit, "DEMO_DAILY_CAP", 100)
    ratelimit.reset()
    ratelimit._ip_counts["tester"] = (ratelimit._hour_key(), 1)
    ratelimit._day_count["day"] = ratelimit._day_key()
    ratelimit._day_count["n"] = 1
    limited = client.post(
        "/qualify",
        json={"signals": {}},
        headers={
            "Accept": "text/html",
            "X-Webhook-Secret": "expected",
            "Sec-Fetch-Dest": "document",
        },
    )
    assert limited.status_code == 429
    assert "retry-after" in limited.headers
    assert limited.json()["detail"]
    assert "text/html" not in limited.headers["content-type"]


def test_docs_hidden_unless_flag(monkeypatch):
    monkeypatch.delenv("ENABLE_DOCS", raising=False)
    hidden = _reload_web()
    assert hidden.app.docs_url is None
    assert hidden.app.redoc_url is None
    assert hidden.app.openapi_url is None
    client = TestClient(hidden.app)
    for path in ("/docs", "/redoc", "/openapi.json"):
        api = client.get(path, headers={"Accept": "application/json"})
        assert api.status_code == 404
        assert api.json()["detail"] == "Not Found"
        browser = client.get(path, headers=BROWSER)
        assert browser.status_code == 404
        assert "text/html" in browser.headers["content-type"]
        assert "swagger" not in browser.text.lower()
        assert "Page not found" in browser.text

    monkeypatch.setenv("ENABLE_DOCS", "true")
    shown = _reload_web()
    try:
        assert shown.app.docs_url == "/docs"
        assert shown.app.redoc_url == "/redoc"
        assert shown.app.openapi_url == "/openapi.json"
        with TestClient(shown.app) as docs:
            spec = docs.get("/openapi.json")
            assert spec.status_code == 200
            assert spec.json()["info"]["title"] == "signal-outbound"
            assert docs.get("/docs").status_code == 200
            assert docs.get("/redoc").status_code == 200
    finally:
        monkeypatch.delenv("ENABLE_DOCS", raising=False)
        _reload_web()


def test_head_on_get_routes_returns_200_without_a_body():
    client = TestClient(web.app)
    for path in ("/", "/signals", "/health"):
        got = client.get(path)
        head = client.head(path)
        assert head.status_code == got.status_code == 200
        assert head.content == b""
        assert head.headers["content-type"].split(";")[0] == got.headers["content-type"].split(";")[0]


def test_sample_page_labels_bad_rows_and_shows_the_walkthrough():
    page = TestClient(web.app).get("/").text
    assert "Sample results" in page
    assert "Run live" in page
    assert 'id="walkthrough"' in page
    assert 'id="walkthrough" hidden' not in page
    assert 'src="/walkthrough.mp4"' in page
    assert 'poster="/walkthrough-poster.jpg"' in page
    assert "autoplay" not in page
    assert 'controls' in page and 'preload="metadata"' in page and "playsinline" in page
    assert "Northside Veterinary Clinic" in page
    assert "Vendor headcount 68" in page
    assert "not Zeta Global" in page
    assert "bit.ly" in page and "clickup.com" in page
    assert "GitHub" in page and "All projects" in page
    assert "https://gtm-hub-bice.vercel.app" in page
    assert "Built by Suraj Santlani" in page
    assert "https://in.linkedin.com/in/freelancersuraj" in page
    assert "https://github.com/rudegoat" in page
    assert "How it works" in page
    assert "max-width: 1120px" in page


def test_live_qualify_reports_would_write_and_does_not_call_out(monkeypatch):
    monkeypatch.setattr(config, "WEBHOOK_SECRET", "expected")
    monkeypatch.setattr(config, "MOCK", True)
    monkeypatch.setattr(config, "ENABLE_WRITES", False)
    ratelimit.reset()
    company = next(
        row for row in web.signals()["companies"] if row["slug"] == "cognism"
    )
    client = TestClient(web.app)
    res = client.post(
        "/qualify",
        json={"signals": company},
        headers={"X-Webhook-Secret": "expected"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["verdict"]["verdict"] == "qualify"
    assert body["writes"]["enabled"] is False
    assert body["writes"]["would_write"].startswith("would write:")
    assert "Slack" in body["writes"]["would_write"]
    assert "opener" in body
    assert "ANTHROPIC" not in res.text
    assert "WEBHOOK_SECRET" not in res.text


def test_oversized_qualify_is_rejected(monkeypatch):
    monkeypatch.setattr(config, "WEBHOOK_SECRET", "expected")
    monkeypatch.setattr(config, "MAX_REQUEST_BYTES", 128)
    ratelimit.reset()
    client = TestClient(web.app)
    res = client.post(
        "/qualify",
        content=b'{"signals": {"slug": "x", "blob": "' + b"a" * 400 + b'"}}',
        headers={"Content-Type": "application/json", "X-Webhook-Secret": "expected"},
    )
    assert res.status_code == 413
    assert "too large" in res.json()["detail"].lower()
    assert "Traceback" not in res.text


def test_model_failure_is_a_friendly_502(monkeypatch):
    from app.qualifier import ModelError

    monkeypatch.setattr(config, "WEBHOOK_SECRET", "expected")
    monkeypatch.setattr(config, "MOCK", False)
    ratelimit.reset()

    def explode(company, model=None, api_key=None):
        raise ModelError("model provider unavailable")

    monkeypatch.setattr(web, "qualify", explode)
    client = TestClient(web.app)
    res = client.post(
        "/qualify",
        json={"signals": {"slug": "cognism", "company": "Cognism"}},
        headers={"X-Webhook-Secret": "expected"},
    )
    assert res.status_code == 502
    assert "Nothing was written" in res.json()["detail"]
    assert "Traceback" not in res.text
    assert "api.anthropic.com" not in res.text


def test_watchlist_drops_known_bad_firmographics():
    import yaml
    from app import config as app_config

    boards = yaml.safe_load((app_config.CONFIG_DIR / "companies.yaml").read_text(encoding="utf-8"))
    by_slug = {row["slug"]: row for row in boards}
    assert by_slug["clickup"]["domain"] == "clickup.com"
    assert "employee_count" not in by_slug["clickup"]
    assert "employee_count" not in by_slug["delinea"]
    assert by_slug["northside"]["company"] == "Northside Veterinary Clinic"
    assert "employee_count" not in by_slug["northside"]
    assert by_slug["zeta"]["company"] == "Zeta"
    assert by_slug["advocate"]["company"] == "Advocate"
    assert "bit.ly" not in (app_config.CONFIG_DIR / "companies.yaml").read_text(encoding="utf-8")


def test_live_scrub_drops_the_false_northside_headcount():
    from app.corrections import prepare_live_signals

    cleaned = prepare_live_signals({
        "slug": "northside",
        "company": "Northside Hospital",
        "employee_count": 16578,
        "industry": "hospitals and health care",
        "sales_roles": 0,
    })
    assert cleaned["company"] == "Northside Veterinary Clinic"
    assert "employee_count" not in cleaned
    assert "industry" not in cleaned
    assert cleaned["sales_roles"] == 0


def test_domain_input_normalizes_and_qualifies_a_bare_host(monkeypatch):
    monkeypatch.setattr(config, "WEBHOOK_SECRET", "expected")
    monkeypatch.setattr(config, "MOCK", True)
    ratelimit.reset()
    client = TestClient(web.app)
    res = client.post(
        "/qualify",
        json={"domain": "https://www.tailscale.com/careers/jobs?x=1"},
        headers={"X-Webhook-Secret": "expected"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["run"]["domain"] == "https://www.tailscale.com"
    assert body["run"]["mode"] == "snapshot"
    assert body["run"]["slug"] == "tailscale"
    assert body["verdict"]["score"] == 82
    assert body["verdict"]["verdict"] == "qualify"
    assert "ANTHROPIC" not in res.text
    assert "WEBHOOK_SECRET" not in res.text

    bare = client.post(
        "/qualify",
        json={"domain": "tailscale.com"},
        headers={"X-Webhook-Secret": "expected"},
    )
    assert bare.status_code == 200
    assert bare.json()["run"]["domain"] == "https://tailscale.com"

    invalid = client.post(
        "/qualify",
        json={"domain": "not a domain"},
        headers={"X-Webhook-Secret": "expected"},
    )
    assert invalid.status_code == 400
    assert "tailscale.com" in invalid.json()["detail"]
    assert "Please enter a URL" not in invalid.text

    unknown = client.post(
        "/qualify",
        json={"domain": "www.contenttorque.com"},
        headers={"X-Webhook-Secret": "expected"},
    )
    assert unknown.status_code == 400
    assert "not on this watchlist" in unknown.json()["detail"]


def test_own_key_is_used_instead_of_the_owner_key(monkeypatch, caplog):
    import json as jsonlib
    import logging

    import httpx

    owner = "sk-ant-owner-key-should-not-leak"
    visitor = "sk-ant-visitor-key-1234567890"
    monkeypatch.setattr(config, "WEBHOOK_SECRET", "expected")
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", owner)
    monkeypatch.setattr(config, "MOCK", False)
    ratelimit.reset()
    captured = {}

    class Resp:
        def raise_for_status(self):
            return None

        def json(self):
            return {"content": [{"text": jsonlib.dumps({
                "size_fit": 0,
                "industry_fit": 0,
                "motion_fit": 0,
                "timing": 0,
                "score": 0,
                "verdict": "reject",
                "reasoning": "No sales motion on this board.",
                "key_signals": [],
                "risks": [],
                "suggested_angle": "",
            })}]}

    def fake_post(url, headers=None, json=None, timeout=None):
        captured["key"] = (headers or {}).get("x-api-key")
        return Resp()

    monkeypatch.setattr(httpx, "post", fake_post)
    caplog.set_level(logging.DEBUG)
    client = TestClient(web.app)
    signals = {"slug": "example", "company": "Example", "sales_roles": 1, "sdr_bdr_roles": 0}
    res = client.post(
        "/qualify",
        json={"signals": signals, "anthropic_api_key": visitor},
        headers={"X-Webhook-Secret": "wrong", "X-Anthropic-Key": visitor},
    )
    assert res.status_code == 200, res.text
    assert captured["key"] == visitor
    assert visitor not in res.text
    assert owner not in res.text
    assert visitor not in caplog.text
    assert owner not in caplog.text

    captured.clear()
    owner_run = client.post(
        "/qualify",
        json={"signals": signals},
        headers={"X-Webhook-Secret": "expected"},
    )
    assert owner_run.status_code == 200, owner_run.text
    assert captured["key"] == owner
    assert owner not in owner_run.text

    rejected = client.post(
        "/qualify",
        json={"signals": signals},
        headers={"X-Anthropic-Key": "too-short", "X-Webhook-Secret": "expected"},
    )
    assert rejected.status_code == 400
    assert "doesn't look valid" in rejected.json()["detail"]


def test_own_key_rate_limit_is_looser_than_the_demo_key(monkeypatch):
    monkeypatch.setattr(config, "WEBHOOK_SECRET", "expected")
    monkeypatch.setattr(config, "MOCK", True)
    monkeypatch.setattr(ratelimit, "DEMO_RATE_PER_HOUR", 1)
    monkeypatch.setattr(ratelimit, "DEMO_DAILY_CAP", 100)
    ratelimit.reset()
    client = TestClient(web.app)
    own = {"X-Anthropic-Key": "sk-ant-own-key-1234567890abcd"}
    for _ in range(2):
        res = client.post("/qualify", json={"domain": "tailscale.com"}, headers=own)
        assert res.status_code == 200, res.text
        assert "sk-ant-own-key" not in res.text
    ratelimit._own_ip_counts["testclient"] = (ratelimit._hour_key(), ratelimit.OWN_KEY_RATE_PER_HOUR)
    blocked = client.post("/qualify", json={"domain": "tailscale.com"}, headers=own)
    assert blocked.status_code == 429
    assert "20 per hour" in blocked.json()["detail"]

    ratelimit.reset()
    demo = {"X-Webhook-Secret": "expected"}
    assert client.post("/qualify", json={"domain": "tailscale.com"}, headers=demo).status_code == 200
    limited = client.post("/qualify", json={"domain": "tailscale.com"}, headers=demo)
    assert limited.status_code == 429
    denied = client.post("/qualify", json={"domain": "tailscale.com"})
    assert denied.status_code == 401
