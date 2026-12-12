import httpx
import pytest

from app import ratelimit
from app.ratelimit import RateLimited, check, client_id_from


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    monkeypatch.delenv("UPSTASH_REDIS_REST_URL", raising=False)
    monkeypatch.delenv("UPSTASH_REDIS_REST_TOKEN", raising=False)
    ratelimit.reset()
    yield
    ratelimit.reset()


def test_hourly_limit_trips_then_reports_retry_after(monkeypatch):
    monkeypatch.setattr(ratelimit, "DEMO_RATE_PER_HOUR", 3)
    monkeypatch.setattr(ratelimit, "DEMO_DAILY_CAP", 100)
    for _ in range(3):
        check("1.2.3.4")
    with pytest.raises(RateLimited) as exc:
        check("1.2.3.4")
    assert exc.value.scope == "hour"
    assert exc.value.retry_after > 0
    assert "sample results" in str(exc.value).lower()


def test_limits_are_per_client(monkeypatch):
    monkeypatch.setattr(ratelimit, "DEMO_RATE_PER_HOUR", 2)
    monkeypatch.setattr(ratelimit, "DEMO_DAILY_CAP", 100)
    check("1.1.1.1")
    check("1.1.1.1")
    check("2.2.2.2")
    with pytest.raises(RateLimited):
        check("1.1.1.1")


def test_daily_ceiling_is_shared_across_visitors(monkeypatch):
    monkeypatch.setattr(ratelimit, "DEMO_RATE_PER_HOUR", 100)
    monkeypatch.setattr(ratelimit, "DEMO_DAILY_CAP", 2)
    check("1.1.1.1")
    check("2.2.2.2")
    with pytest.raises(RateLimited) as exc:
        check("3.3.3.3")
    assert exc.value.scope == "daily"


def test_client_id_prefers_forwarded_header():
    class Req:
        headers = {"x-forwarded-for": "203.0.113.9, 70.41.3.18"}
        client = type("C", (), {"host": "10.0.0.1"})()

    assert client_id_from(Req()) == "203.0.113.9"

    class Direct:
        headers: dict = {}
        client = type("C", (), {"host": "10.0.0.1"})()

    assert client_id_from(Direct()) == "10.0.0.1"


def test_upstash_counts_when_configured(monkeypatch):
    monkeypatch.setenv("UPSTASH_REDIS_REST_URL", "https://example.upstash.io")
    monkeypatch.setenv("UPSTASH_REDIS_REST_TOKEN", "secret-token")
    monkeypatch.setattr(ratelimit, "DEMO_RATE_PER_HOUR", 5)
    monkeypatch.setattr(ratelimit, "DEMO_DAILY_CAP", 40)
    calls = {}

    class Resp:
        def raise_for_status(self):
            return None

        def json(self):
            return [{"result": 1}, {"result": 1}, {"result": 1}, {"result": 1}]

    def fake_post(url, headers=None, json=None, timeout=None):
        calls["url"] = url
        calls["auth"] = headers["Authorization"]
        calls["json"] = json
        return Resp()

    monkeypatch.setattr(httpx, "post", fake_post)
    check("203.0.113.9")
    assert calls["url"] == "https://example.upstash.io/pipeline"
    assert calls["auth"] == "Bearer secret-token"
    assert calls["json"][0][0] == "INCR"
    assert "203.0.113.9" in calls["json"][0][1]
    assert "secret-token" not in str(RateLimited(1, "hour"))


def test_upstash_over_cap_is_429_shaped(monkeypatch):
    monkeypatch.setenv("UPSTASH_REDIS_REST_URL", "https://example.upstash.io")
    monkeypatch.setenv("UPSTASH_REDIS_REST_TOKEN", "secret-token")
    monkeypatch.setattr(ratelimit, "DEMO_RATE_PER_HOUR", 5)
    monkeypatch.setattr(ratelimit, "DEMO_DAILY_CAP", 40)

    class Resp:
        def raise_for_status(self):
            return None

        def json(self):
            return [{"result": 6}, {"result": 1}, {"result": 3}, {"result": 1}]

    monkeypatch.setattr(httpx, "post", lambda *a, **k: Resp())
    with pytest.raises(RateLimited) as exc:
        check("203.0.113.9")
    assert exc.value.scope == "hour"


def test_own_key_hourly_cap_does_not_use_the_owner_daily_counter(monkeypatch):
    monkeypatch.setattr(ratelimit, "DEMO_RATE_PER_HOUR", 1)
    monkeypatch.setattr(ratelimit, "DEMO_DAILY_CAP", 1)
    for _ in range(20):
        check("9.9.9.9", own_key=True)
    with pytest.raises(RateLimited) as exc:
        check("9.9.9.9", own_key=True)
    assert exc.value.own_key is True
    assert exc.value.scope == "hour"
    # The owner's daily counter was not charged, so a demo run still fits.
    check("8.8.8.8")


def test_own_key_upstash_skips_the_shared_daily_key(monkeypatch):
    monkeypatch.setenv("UPSTASH_REDIS_REST_URL", "https://example.upstash.io")
    monkeypatch.setenv("UPSTASH_REDIS_REST_TOKEN", "secret-token")
    calls = {}

    class Resp:
        def raise_for_status(self):
            return None

        def json(self):
            return [{"result": 1}, {"result": 1}]

    def fake_post(url, headers=None, json=None, timeout=None):
        calls["json"] = json
        return Resp()

    monkeypatch.setattr(httpx, "post", fake_post)
    check("203.0.113.9", own_key=True)
    assert calls["json"][0][0] == "INCR"
    assert calls["json"][0][1].startswith("so:own:h:")
    assert len(calls["json"]) == 2
    assert all("so:d:" not in cmd[1] for cmd in calls["json"])


def test_upstash_failure_falls_back_to_memory(monkeypatch):
    monkeypatch.setenv("UPSTASH_REDIS_REST_URL", "https://example.upstash.io")
    monkeypatch.setenv("UPSTASH_REDIS_REST_TOKEN", "secret-token")
    monkeypatch.setattr(ratelimit, "DEMO_RATE_PER_HOUR", 1)
    monkeypatch.setattr(ratelimit, "DEMO_DAILY_CAP", 10)

    def boom(*args, **kwargs):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(httpx, "post", boom)
    check("9.9.9.9")
    with pytest.raises(RateLimited):
        check("9.9.9.9")
