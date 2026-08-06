"""Web demo: live hiring signals -> ICP verdicts -> guardrailed openers."""
import json
import logging

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse

from app import config
from app.collector import collect
from app.openers import generate_opener
from app.qualifier import qualify
from app.ratelimit import RateLimited, check, client_id_from

logging.basicConfig(level=logging.INFO)
app = FastAPI(title="signal-outbound", version="1.0.0")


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


PAGE = """<!doctype html>
<html><head><title>Signal Outbound — live demo</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
 :root{--ink:#16232e;--mut:#5c6b78;--line:#dde4ea;--brand:#1f4e5f;--ok:#1a7f4e;--bad:#b3392e}
 *{box-sizing:border-box}
 body{font-family:system-ui,sans-serif;background:#f2f5f7;color:var(--ink);margin:0;
      padding:2.5rem 1rem;display:flex;flex-direction:column;align-items:center;gap:1.25rem}
 .card{background:#fff;border:1px solid var(--line);border-radius:12px;
       box-shadow:0 2px 10px rgba(22,35,46,.06);padding:1.75rem;width:100%;max-width:880px}
 h1{font-size:1.25rem;margin:0 0 .25rem}
 .sub{color:var(--mut);font-size:.85rem;margin:0 0 1rem}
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
 .stack a{color:var(--brand)}
</style></head><body>
<div class="card">
 <h1>Signal-Based Outbound</h1>
 <p class="sub">Buying signal: companies actively hiring sales teams (public Greenhouse/Lever
 job boards — real, live data). Each company is qualified against a written ICP by an LLM whose
 accuracy is tracked with a hand-labeled eval set; qualified accounts get a guardrailed opener.
 Nothing here sends email.</p>
 <table id="t"><tr><th>Company</th><th class="num">Sales roles</th><th class="num">SDR/BDR</th>
 <th class="num">Senior</th><th class="num">Total open</th><th></th></tr></table>
</div>
<div class="card" id="result" style="display:none"></div>
<div class="card stack">
 <h2>Built with</h2>
 <div class="grp"><span class="lbl">Runtime</span><span class="tag py">Python 3.12</span><span class="tag py">FastAPI</span><span class="tag py">Vercel serverless</span></div><div class="grp"><span class="lbl">Signals</span><span class="tag api">Greenhouse API</span><span class="tag api">Lever API</span><span class="tag api">Ashby API</span></div><div class="grp"><span class="lbl">Firmographics</span><span class="tag api">AI-Ark company search</span></div><div class="grp"><span class="lbl">LLM</span><span class="tag ai">Claude API (Messages)</span><span class="tag ai">claude-haiku-4-5</span></div><div class="grp"><span class="lbl">Validation</span><span class="tag py">pydantic</span><span class="tag py">rubric dimensions must sum</span><span class="tag py">eval harness</span></div><div class="grp"><span class="lbl">Config</span><span class="tag py">YAML watchlist</span><span class="tag py">Markdown ICP</span></div>
 <p class="note">All three job-board APIs are public - no auth, no scraping. Nothing in this service sends email &middot;
 <a href="https://github.com/rudegoat/signal-outbound" target="_blank" rel="noopener">Source on GitHub</a></p>
</div>

<script>
/* Access key handling.
   Accept ?key=... once, remember it in localStorage, then strip it from the
   URL so a live access key never sits in the address bar during a screen
   share. Every later visit reads it from storage, so refreshing or typing
   the bare domain keeps working. */
const KEY_STORE='gtm_demo_key';
(function(){
  const p=new URLSearchParams(location.search).get('key');
  if(p){localStorage.setItem(KEY_STORE,p);history.replaceState({},'',location.pathname);}
})();
function demoKey(){return localStorage.getItem(KEY_STORE)||'';}
function promptForKey(){
  const k=prompt('Demo access key (stored in this browser only):','');
  if(k){localStorage.setItem(KEY_STORE,k.trim());location.reload();}
}
function keyBanner(){
  if(demoKey())return;
  const b=document.createElement('div');
  b.style.cssText='background:#fff6e5;border:1px solid #f0c775;border-radius:10px;'+
    'padding:.9rem 1.1rem;max-width:880px;width:100%;font-size:.88rem;color:#6b4e00';
  b.innerHTML='This demo is access-key gated so strangers cannot spend its vendor credits. '+
    '<button style="margin-left:.6rem;padding:.35rem .8rem;border:0;border-radius:6px;'+
    'background:#1f4e5f;color:#fff;font:inherit;font-weight:600;cursor:pointer" '+
    'onclick="promptForKey()">Enter key</button>';
  document.body.insertBefore(b,document.body.firstChild);
}
document.addEventListener('DOMContentLoaded',keyBanner);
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
 try{
  const key=demoKey();
  const res=await fetch('/qualify',{method:'POST',
   headers:{'Content-Type':'application/json','X-Webhook-Secret':key},
   body:JSON.stringify({signals:DATA[slug]})});
  const d=await res.json();
  if(!res.ok){out.innerHTML='<p class="err">'+(res.status===401?'Access key missing or invalid.':JSON.stringify(d.detail))+'</p>';}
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


@app.get("/", response_class=HTMLResponse)
def page():
    return PAGE


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8003)
