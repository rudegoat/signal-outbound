"""Web demo: demo hiring signals -> ICP verdicts -> guardrailed openers."""
import json
import logging

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler as default_http_exception_handler
from fastapi.responses import HTMLResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import config
from app.collector import collect
from app.openers import generate_opener
from app.qualifier import qualify
from app.ratelimit import RateLimited, check, client_id_from

logging.basicConfig(level=logging.INFO)
app = FastAPI(
    title="signal-outbound",
    version="1.0.0",
    docs_url="/docs" if config.ENABLE_DOCS else None,
    redoc_url="/redoc" if config.ENABLE_DOCS else None,
    openapi_url="/openapi.json" if config.ENABLE_DOCS else None,
)


def _gate(request: Request, secret: str) -> None:
    """Auth plus rate limiting -- qualification spends Claude tokens and
    /collect hammers third-party job boards we don't own."""
    if config.WEBHOOK_SECRET and secret != config.WEBHOOK_SECRET:
        raise HTTPException(status_code=401, detail="invalid access key")
    try:
        check(client_id_from(request))
    except RateLimited as limited:
        raise HTTPException(status_code=429, detail=str(limited),
                            headers={"Retry-After": str(limited.retry_after)})


@app.get("/health")
def health():
    return {"status": "ok", "mock": config.MOCK}


@app.get("/signals")
def signals():
    # served from the committed snapshot for instant page load; /collect refreshes live
    return json.loads((config.FIXTURES_DIR / "signals.json").read_text(encoding="utf-8"))


@app.post("/collect")
def collect_live(request: Request, x_webhook_secret: str = Header(default="")):
    _gate(request, x_webhook_secret)
    return collect()


@app.post("/qualify")
def qualify_endpoint(payload: dict, request: Request,
                     x_webhook_secret: str = Header(default="")):
    _gate(request, x_webhook_secret)
    company = payload.get("signals") or {}
    verdict = qualify(company)
    result = {"verdict": verdict.model_dump()}
    if verdict.verdict == "qualify":
        result["opener"] = generate_opener(company, verdict.suggested_angle)
    return result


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


CSS = """
 :root{--ink:#16232e;--mut:#5c6b78;--line:#dde4ea;--brand:#1f4e5f;--ok:#1a7f4e;--bad:#b3392e}
 *{box-sizing:border-box}
 body{font-family:system-ui,sans-serif;background:#f2f5f7;color:var(--ink);margin:0;
      padding:2.5rem 1rem;display:flex;flex-direction:column;align-items:center;gap:1.25rem}
 .card{background:#fff;border:1px solid var(--line);border-radius:12px;
       box-shadow:0 2px 10px rgba(22,35,46,.06);padding:1.75rem;width:100%;max-width:880px}
 h1{font-size:1.25rem;margin:0 0 .25rem}
 .sub{color:var(--mut);font-size:.85rem;margin:0 0 1rem}
 .outcome{font-size:1.05rem;font-weight:600;line-height:1.45;margin:0 0 .85rem}
 a{color:var(--brand)}
 .tablewrap{width:100%;overflow-x:auto}
 table{width:100%;border-collapse:collapse}
 td,th{padding:.5rem .45rem;border-bottom:1px solid var(--line);text-align:left;font-size:.86rem}
 th{color:var(--mut);font-size:.72rem;text-transform:uppercase;letter-spacing:.04em}
 td.num{text-align:right;font-variant-numeric:tabular-nums}
 button{padding:.45rem .8rem;border:0;border-radius:8px;background:var(--brand);color:#fff;
        font:inherit;font-weight:600;cursor:pointer;font-size:.8rem}
 button:disabled{opacity:.5;cursor:wait}
 .chip{display:inline-block;border-radius:99px;padding:.15rem .6rem;font-size:.75rem;font-weight:600}
 .q{background:#e7f5ed;color:var(--ok)} .r{background:#fbeae8;color:var(--bad)}
 .opener{background:#f7f9fa;border-left:4px solid var(--brand);border-radius:8px;
         padding:.9rem 1rem;font-size:.95rem;margin:.75rem 0}
 .err{color:var(--bad);font-weight:600}
 .keyrow{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;margin:0 0 .35rem}
 .keyrow input{flex:1;min-width:12rem;padding:.45rem .6rem;border:1px solid var(--line);
               border-radius:8px;font:inherit;font-size:.85rem;color:var(--ink);background:#fff}
 .keyrow input:focus{outline:2px solid #c5d5dc;border-color:var(--brand)}
 .keynote{font-size:.8rem;color:var(--mut)}
 .keywhy{font-size:.78rem;color:var(--mut);margin:.15rem 0 .95rem}
 #keycard.bad{background:#fdf6f5;border:1px solid #e7b4ae;border-radius:8px;
              padding:.65rem .7rem .15rem;margin-bottom:.85rem}
 #keyhint{margin:.15rem 0 .7rem;font-size:.85rem}

 .stack{margin-top:.2rem}
 .stack h2{font-size:.95rem;margin:0 0 .15rem}
 .stack .grp{display:flex;flex-wrap:wrap;gap:.35rem;align-items:center;margin:.55rem 0}
 .stack .lbl{font-size:.7rem;text-transform:uppercase;letter-spacing:.05em;
             color:var(--mut);min-width:96px}
 .tag{display:inline-block;border-radius:6px;padding:.2rem .55rem;font-size:.75rem;
      font-weight:600;border:1px solid var(--line);background:#fbfcfd;color:var(--ink)}
 .tag.api{background:#eaf1f4;border-color:#cfe0e6;color:var(--brand)}
 .tag.ai{background:#f3ecfa;border-color:#e0d0f0;color:#5b3d8a}
 .tag.py{background:#eef5ee;border-color:#d3e6d3;color:#2c6b3f}
 .stack .note{font-size:.78rem;color:var(--mut);margin:.7rem 0 0;line-height:1.5}
"""

PAGE = """<!doctype html>
<html><head><title>Signal Outbound — live demo</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>""" + CSS + """</style></head><body>
<div class="card">
 <p class="outcome">Qualifies companies hiring sales teams against a written ICP. On this demo data, 6 of 43 qualify, with 29 distinct scores (range 0–82).</p>
 <h1>Signal-Based Outbound</h1>
 <p class="sub">Live demo instance on demo data: a committed snapshot from the public Greenhouse, Lever, and Ashby APIs. Qualified accounts get a guardrailed opener. Nothing here sends email.</p>
 <div id="keycard">
  <div class="keyrow">
   <span id="keystate" class="chip r" aria-live="polite">Locked</span>
   <input id="access-key" type="password" autocomplete="off" spellcheck="false"
          placeholder="Demo access key" aria-label="Demo access key">
   <button type="button" id="keysave">Save key</button>
   <span class="keynote">No key? Request access: <a href="mailto:surajsantlaniwork@gmail.com">surajsantlaniwork@gmail.com</a></span>
  </div>
  <p id="keyhint" class="err" style="display:none" role="alert"></p>
  <p class="keywhy">This demo is access-key gated so strangers cannot spend its vendor credits. The key stays in this browser.</p>
 </div>
 <div class="tablewrap"><table id="t"><tr><th>Company</th><th class="num">Sales roles</th><th class="num">SDR/BDR</th>
 <th class="num">Senior</th><th class="num">Total open</th><th></th></tr></table></div>
</div>
<div class="card" id="result" style="display:none"></div>
<div class="card stack">
 <h2>Built with</h2>
 <div class="grp"><span class="lbl">Runtime</span><span class="tag py">Python 3.12</span><span class="tag py">FastAPI</span><span class="tag py">Vercel serverless</span></div><div class="grp"><span class="lbl">Signals</span><span class="tag api">Greenhouse API</span><span class="tag api">Lever API</span><span class="tag api">Ashby API</span></div><div class="grp"><span class="lbl">Firmographics</span><span class="tag api">AI-Ark company search</span></div><div class="grp"><span class="lbl">LLM</span><span class="tag ai">Claude API (Messages)</span><span class="tag ai">claude-haiku-4-5</span></div><div class="grp"><span class="lbl">Validation</span><span class="tag py">pydantic</span><span class="tag py">rubric dimensions must sum</span><span class="tag py">eval harness</span></div><div class="grp"><span class="lbl">Config</span><span class="tag py">YAML watchlist</span><span class="tag py">Markdown ICP</span></div>
 <p class="note">All three job-board APIs are public - no auth, no scraping. Nothing in this service sends email.
 Labels hand-assigned against the written ICP by a reviewer, n=43, demo data.
 Against the committed verdicts: accuracy 23/43, precision 6/6, recall 6/26.
 Confusion matrix: true positive 6, false positive 0, false negative 20, true negative 17.
 Counts are exact, not rounded.
 <a href="https://github.com/rudegoat/signal-outbound/blob/main/eval/history.md" target="_blank" rel="noopener">Eval history</a>
 &middot; <a href="https://github.com/rudegoat/signal-outbound" target="_blank" rel="noopener">Source on GitHub</a></p>
 <p class="note">Misses (reviewer qualify, committed verdict reject): Abnormal Security, Airlock Digital, Amplitude, Carta, ClickUp, Culture Amp, Delinea, Grafana Labs, Greenhouse, Hightouch, Iterable, Kong, Mercury, Outreach, Pigment, Plaid, Pleo, Postman, Profound, Vanta.</p>
</div>

<script>
/* Access key handling.
   Accept ?key=... once, remember it in localStorage, then strip it from the
   URL so a live access key never sits in the address bar during a screen
   share. Every later visit reads it from storage, so refreshing or typing
   the bare domain keeps working. The key is not written back into the field. */
const KEY_STORE='gtm_demo_key';
(function(){
  const p=new URLSearchParams(location.search).get('key');
  if(p){localStorage.setItem(KEY_STORE,p.trim());history.replaceState({},'',location.pathname);}
})();
function demoKey(){return (localStorage.getItem(KEY_STORE)||'').trim();}
function renderKeyState(){
  const has=!!demoKey();
  const chip=document.getElementById('keystate');
  chip.textContent=has?'Unlocked':'Locked';
  chip.className='chip '+(has?'q':'r');
  const input=document.getElementById('access-key');
  if(!input.value) input.placeholder=has?'Key saved in this browser':'Demo access key';
}
function saveKey(){
  const input=document.getElementById('access-key');
  const v=input.value.trim();
  const hint=document.getElementById('keyhint');
  if(!v){
    hint.style.display='block';
    hint.textContent=demoKey()
      ? 'A key is already saved in this browser. Paste a new one to replace it.'
      : 'Enter a key, then press Save key.';
    return;
  }
  localStorage.setItem(KEY_STORE,v);
  input.value='';
  renderKeyState();
  hint.style.display='none';
  hint.textContent='';
  document.getElementById('keycard').classList.remove('bad');
}
function showKeyError(msg){
  const hint=document.getElementById('keyhint');
  hint.style.display='block';
  hint.textContent=msg;
  document.getElementById('keycard').classList.add('bad');
  const card=document.getElementById('keycard');
  if(card.scrollIntoView) card.scrollIntoView({block:'center'});
  document.getElementById('access-key').focus();
}
document.getElementById('keysave').addEventListener('click', saveKey);
document.getElementById('access-key').addEventListener('keydown', function(e){
  if(e.key==='Enter'){e.preventDefault();saveKey();}
});
renderKeyState();
const out=document.getElementById('result');let DATA={};
async function load(){
 const d=await (await fetch('/signals')).json();
 const t=document.getElementById('t');
 d.companies.sort((a,b)=>b.sales_roles-a.sales_roles);
 for(const c of d.companies){DATA[c.slug]=c;
  const tr=document.createElement('tr');
  tr.innerHTML='<td>'+c.company+'</td><td class="num">'+c.sales_roles+'</td>'+
   '<td class="num">'+c.sdr_bdr_roles+'</td><td class="num">'+c.senior_sales_roles+'</td>'+
   '<td class="num">'+c.total_open_roles+'</td>'+
   '<td><button onclick="go(\\''+c.slug+'\\',this)">Qualify</button></td>';
  t.appendChild(tr);}
}
async function go(slug,btn){
 btn.disabled=true;btn.textContent='Judging…';
 out.style.display='block';
 out.innerHTML='<p class="sub">Scoring against the ICP, drafting opener if qualified…</p>';
 document.getElementById('keyhint').style.display='none';
 document.getElementById('keycard').classList.remove('bad');
 try{
  const key=demoKey();
  const res=await fetch('/qualify',{method:'POST',
   headers:{'Content-Type':'application/json','X-Webhook-Secret':key},
   body:JSON.stringify({signals:DATA[slug]})});
  const d=await res.json();
  if(!res.ok){
    if(res.status===401){
      const msg='That access key was rejected. Enter it in the access key field above and press Save key, then try again.';
      out.innerHTML='<p class="err">'+msg+'</p>';
      showKeyError(msg);
    }else{
      out.innerHTML='<p class="err">'+JSON.stringify(d.detail)+'</p>';
    }
  }
  else{
   const v=d.verdict;
   out.innerHTML='<h1>'+DATA[slug].company+' <span class="chip '+(v.verdict==='qualify'?'q':'r')+'">'+
    v.verdict+' · '+v.score+'/100</span></h1>'+
    '<p class="sub">'+v.reasoning+'</p>'+
    (v.key_signals.length?'<b>Key signals</b><ul>'+v.key_signals.map(s=>'<li>'+s+'</li>').join('')+'</ul>':'')+
    (d.opener?'<b>Draft opener'+(d.opener.flagged?' — ⚠ flagged for review':'')+'</b>'+
      '<div class="opener">'+d.opener.opener+'</div>':'');
  }
 }catch(e){out.innerHTML='<p class="err">'+e+'</p>';}
 btn.disabled=false;btn.textContent='Qualify';
}
load();
</script></body></html>"""

NOT_FOUND_PAGE = """<!doctype html>
<html><head><title>Not found — Signal Outbound</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>""" + CSS + """</style></head><body>
<div class="card">
 <h1>Page not found</h1>
 <p class="sub">That address is not part of this demo. The qualifier is on the home page.</p>
 <p><a href="/">Back to the demo</a></p>
</div>
</body></html>"""


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404 and _wants_html(request):
        return HTMLResponse(NOT_FOUND_PAGE, status_code=404)
    return await default_http_exception_handler(request, exc)


@app.get("/", response_class=HTMLResponse)
def page():
    return PAGE


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8003)
