"""Public demo polish: honest page, key field, HTML 404s, docs hidden by default."""
import importlib
import time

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
    assert "Live demo instance on demo data" in page
    assert 'id="access-key"' in page
    assert "Save key" in page
    assert "Locked" in page and "Unlocked" in page
    assert "No key? Request access:" in page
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
    monkeypatch.setattr(ratelimit, "MAX_PER_WINDOW", 1)
    ratelimit._hits.clear()
    ratelimit._daily.clear()
    ratelimit._hits["tester"].append(time.time())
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
