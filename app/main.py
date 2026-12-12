"""Web demo: snapshot verdicts, and a key-gated live qualify."""
import json
import logging
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler as default_http_exception_handler
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import config
from app.collector import board_for_host, collect, collect_board
from app.corrections import prepare_live_signals
from app.domains import normalize_domain
from app.openers import generate_opener
from app.page import render_not_found, render_page
from app.qualifier import ModelError, qualify
from app.ratelimit import RateLimited, check, client_id_from

# Printable ASCII, no spaces. Long enough to be a real key, short enough to cap.
_KEY_RE = re.compile(r"^[\x21-\x7e]{20,200}$")
_DOMAIN_ERROR = (
    "Enter a company domain such as tailscale.com. A full URL is fine; the path is ignored."
)

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

app = FastAPI(
    title="signal-outbound",
    version="1.0.0",
    docs_url="/docs" if config.ENABLE_DOCS else None,
    redoc_url="/redoc" if config.ENABLE_DOCS else None,
    openapi_url="/openapi.json" if config.ENABLE_DOCS else None,
)


class HeadToGetMiddleware:
    """FastAPI does not answer HEAD on a GET route, so probes get 405.

    Uvicorn then raises 'Exception in ASGI application' because the 405 JSON
    body is longer than the empty body a HEAD response is allowed to send.
    Rewrite a copy of the scope to GET and drop the body on the way out.
    The server's own scope stays HEAD, which is what Uvicorn checks.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http" or scope.get("method") != "HEAD":
            await self.app(scope, receive, send)
            return
        inner = dict(scope)
        inner["method"] = "GET"

        async def send_head(message):
            kind = message["type"]
            if kind == "http.response.start":
                await send(message)
                return
            if kind == "http.response.body":
                if not message.get("more_body"):
                    await send({"type": "http.response.body", "body": b""})
                return
            await send(message)

        await self.app(inner, receive, send_head)


app.add_middleware(HeadToGetMiddleware)


def _take_user_key(request: Request, payload: dict) -> str:
    """Return a visitor Anthropic key, or "" when this request uses the demo key.

    The value is never logged. It is removed from the payload so later steps
    cannot echo it.
    """
    body = payload.pop("anthropic_api_key", None)
    header = request.headers.get("x-anthropic-key", "")
    raw = header if isinstance(header, str) and header.strip() else (body if isinstance(body, str) else "")
    text = raw.strip()
    if not text:
        return ""
    if not _KEY_RE.fullmatch(text):
        raise HTTPException(
            status_code=400,
            detail="That Anthropic API key doesn't look valid. Paste the key from the Anthropic console.",
        )
    return text


def _gate(request: Request, *, own_key: bool) -> None:
    """Auth plus rate limiting. Qualification spends model tokens."""
    if not own_key:
        secret = request.headers.get("x-webhook-secret", "")
        if config.WEBHOOK_SECRET and secret != config.WEBHOOK_SECRET:
            raise HTTPException(status_code=401, detail="invalid access key")
    try:
        check(client_id_from(request), own_key=own_key)
    except RateLimited as limited:
        raise HTTPException(
            status_code=429,
            detail=str(limited),
            headers={"Retry-After": str(limited.retry_after)},
        )


def _precheck_domain(payload: dict) -> None:
    raw = payload.get("domain")
    if not isinstance(raw, str) or not raw.strip():
        return
    if normalize_domain(raw) is None:
        raise HTTPException(status_code=400, detail=_DOMAIN_ERROR)


def _signals_for_request(payload: dict) -> tuple[dict, dict]:
    raw_domain = payload.get("domain")
    if isinstance(raw_domain, str) and raw_domain.strip():
        normalized = normalize_domain(raw_domain)
        if normalized is None:
            raise HTTPException(status_code=400, detail=_DOMAIN_ERROR)
        host = urlparse(normalized).hostname or ""
        board = board_for_host(host)
        if board is None:
            raise HTTPException(
                status_code=400,
                detail="That domain is not on this watchlist. Try tailscale.com.",
            )
        if config.MOCK:
            snapshot = json.loads((config.FIXTURES_DIR / "signals.json").read_text(encoding="utf-8"))
            company = next((row for row in snapshot["companies"] if row.get("slug") == board["slug"]), None)
            if company is None:
                raise HTTPException(status_code=400, detail="That company is not in the saved snapshot.")
            company = prepare_live_signals(dict(company))
            meta = {
                "domain": normalized,
                "mode": "snapshot",
                "collected_at": snapshot.get("collected_at"),
            }
        else:
            company = collect_board(board)
            if company is None:
                raise HTTPException(
                    status_code=502,
                    detail="That public job board did not respond. Nothing was written.",
                )
            company = prepare_live_signals(company)
            meta = {
                "domain": normalized,
                "mode": "live",
                "collected_at": datetime.now(timezone.utc).isoformat(),
            }
        if board.get("domain"):
            company["domain"] = board["domain"]
        meta.update({
            "company": company.get("company"),
            "slug": company.get("slug"),
            "source": company.get("source"),
            "sales_roles": company.get("sales_roles"),
            "sdr_bdr_roles": company.get("sdr_bdr_roles"),
            "total_open_roles": company.get("total_open_roles"),
            "sales_roles_posted_30d": company.get("sales_roles_posted_30d"),
        })
        return company, meta

    company = payload.get("signals") or {}
    if not isinstance(company, dict):
        raise HTTPException(status_code=400, detail="signals must be an object.")
    company = prepare_live_signals(company)
    if len(json.dumps(company)) > config.MAX_REQUEST_BYTES:
        raise HTTPException(status_code=413, detail="That company payload is too large for this demo.")
    return company, {
        "domain": None,
        "mode": "posted",
        "collected_at": None,
        "company": company.get("company"),
        "slug": company.get("slug"),
        "source": company.get("source"),
        "sales_roles": company.get("sales_roles"),
        "sdr_bdr_roles": company.get("sdr_bdr_roles"),
        "total_open_roles": company.get("total_open_roles"),
        "sales_roles_posted_30d": company.get("sales_roles_posted_30d"),
    }


def _writes_report(company: dict, verdict: str) -> dict:
    name = company.get("company") or company.get("slug") or "this company"
    if verdict == "qualify":
        local = f"a qualified.csv row and an openers.csv row for {name}"
    else:
        local = f"a rejected row in the local export for {name}"
    if config.ENABLE_WRITES:
        return {
            "enabled": True,
            "would_write": (
                "Writes are enabled, but this demo has no CRM or Slack client, "
                "so nothing was sent."
            ),
        }
    return {
        "enabled": False,
        "would_write": (
            f"would write: {local}. No CRM record, Slack post, or email was sent."
        ),
    }


async def _json_body(request: Request) -> dict:
    raw = await request.body()
    if len(raw) > config.MAX_REQUEST_BYTES:
        raise HTTPException(status_code=413, detail="That request is too large for this demo.")
    if not raw:
        return {}
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Send a JSON object with a signals field.")
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Send a JSON object with a signals field.")
    return payload


def _media_q(accept: str, media: str) -> float:
    """Highest q for an exact media type. Missing types score 0."""
    best = 0.0
    seen = False
    for part in accept.split(","):
        pieces = [p.strip() for p in part.split(";") if p.strip()]
        if not pieces or pieces[0].lower() != media:
            continue
        q = 1.0
        for param in pieces[1:]:
            if param.lower().startswith("q="):
                try:
                    q = float(param.split("=", 1)[1])
                except ValueError:
                    q = 0.0
        seen = True
        if q > best:
            best = q
    return best if seen else 0.0


def _wants_html(request: Request) -> bool:
    """Browser navigations ask for an HTML page. API clients ask for JSON or */*."""
    if request.headers.get("sec-fetch-dest", "").lower() == "document":
        return True
    accept = request.headers.get("accept", "")
    return _media_q(accept, "text/html") > _media_q(accept, "application/json")


def _file_or_404(name: str, media_type: str):
    path = config.ROOT / "public" / name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Not Found")
    return FileResponse(path, media_type=media_type)


@app.get("/health")
def health():
    return {"status": "ok", "mock": config.MOCK}


@app.get("/signals")
def signals():
    # served from the committed snapshot for instant page load; /collect refreshes live
    return json.loads((config.FIXTURES_DIR / "signals.json").read_text(encoding="utf-8"))


@app.get("/walkthrough.mp4")
def walkthrough_video():
    return _file_or_404("walkthrough.mp4", "video/mp4")


@app.get("/walkthrough-poster.jpg")
def walkthrough_poster():
    return _file_or_404("walkthrough-poster.jpg", "image/jpeg")


@app.post("/collect")
async def collect_live(request: Request):
    payload = await _json_body(request)
    user_key = _take_user_key(request, payload)
    _gate(request, own_key=bool(user_key))
    return collect()


@app.post("/qualify")
async def qualify_endpoint(request: Request):
    payload = await _json_body(request)
    user_key = _take_user_key(request, payload)
    _precheck_domain(payload)
    _gate(request, own_key=bool(user_key))
    company, meta = _signals_for_request(payload)
    # user_key is local to this request. Do not log it or put it on the response.
    try:
        verdict = qualify(company, api_key=user_key or None)
    except ModelError:
        log.warning("qualify failed for slug=%s", company.get("slug"))
        raise HTTPException(
            status_code=502,
            detail="The model provider did not complete this run. Nothing was written.",
        )
    result = {
        "verdict": verdict.model_dump(),
        "writes": _writes_report(company, verdict.verdict),
        "run": meta,
    }
    if verdict.verdict == "qualify":
        try:
            opener = generate_opener(company, verdict.suggested_angle, api_key=user_key or None)
            if config.MOCK:
                opener = {**opener, "source": "template"}
            result["opener"] = opener
        except ModelError:
            result["opener"] = None
            result["opener_error"] = "The opener draft did not complete. The verdict above still stands."
    return result


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404 and _wants_html(request):
        return HTMLResponse(render_not_found(), status_code=404)
    return await default_http_exception_handler(request, exc)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    if isinstance(exc, StarletteHTTPException):
        return await http_exception_handler(request, exc)
    log.exception("unhandled error on %s", request.url.path)
    if _wants_html(request):
        return HTMLResponse(render_not_found(), status_code=500)
    return JSONResponse(
        status_code=500,
        content={"detail": "Something went wrong on this demo. Sample results are still on the home page."},
    )


@app.get("/", response_class=HTMLResponse)
def page():
    return render_page()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8003)
