"""Server-rendered demo page. Sample rows come from the committed snapshot."""
import html
import json
from datetime import datetime

from app import config
from app.corrections import CORRECTIONS

CSS = """
:root {
  --bg: #FAFAFA;
  --surface: #FFFFFF;
  --border: #E5E7EB;
  --text: #0A0A0A;
  --muted: #6B7280;
  --accent: #4F46E5;
  --accent-ink: #FFFFFF;
  --soft: #F3F4F6;
  --shadow: 0 1px 2px rgba(10, 10, 10, 0.04), 0 8px 24px rgba(10, 10, 10, 0.04);
  --sans: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  --mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: var(--sans);
  font-size: 16px;
  line-height: 1.5;
}
a { color: var(--accent); text-decoration-thickness: 1px; text-underline-offset: 3px; }
a:hover { text-decoration-thickness: 2px; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.skip {
  position: absolute; left: 8px; top: -40px; background: var(--surface);
  padding: 8px 12px; border-radius: 8px; z-index: 30;
}
.skip:focus { top: 8px; }
.wrap { width: min(1120px, calc(100% - 32px)); margin: 0 auto; }
.topbar {
  position: sticky; top: 0; z-index: 20;
  background: rgba(250, 250, 250, 0.92);
  border-bottom: 1px solid var(--border);
  backdrop-filter: blur(10px);
}
.bar {
  min-height: 56px;
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
}
.brand {
  display: inline-flex; align-items: center; gap: 8px;
  color: var(--text); text-decoration: none; font-weight: 600; letter-spacing: -0.01em;
}
.brand svg { display: block; }
.nav { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
.nav a.quiet {
  color: var(--text); text-decoration: none; font-size: 14px; font-weight: 500;
  padding: 8px 10px; border-radius: 8px;
}
.nav a.quiet:hover { background: var(--soft); }
.btn, button.btn {
  display: inline-flex; align-items: center; justify-content: center;
  border-radius: 8px; border: 1px solid transparent;
  background: var(--accent); color: var(--accent-ink);
  font: inherit; font-size: 14px; font-weight: 600;
  padding: 8px 14px; cursor: pointer; text-decoration: none;
}
.btn.secondary, button.btn.secondary {
  background: var(--surface); color: var(--text); border-color: var(--border);
}
button.btn:disabled { opacity: 0.55; cursor: wait; }
.hero { padding: 48px 0 16px; }
.eyebrow {
  margin: 0 0 12px; color: var(--muted); font-size: 13px; font-weight: 600;
  letter-spacing: 0.04em; text-transform: uppercase;
}
h1 {
  margin: 0; max-width: 18em;
  font-size: 40px; line-height: 1.15; letter-spacing: -0.03em; font-weight: 600;
}
.lede { margin: 16px 0 0; max-width: 42em; color: var(--muted); font-size: 16px; }
.metrics {
  margin: 32px 0 8px;
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px;
}
.metric {
  background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
  box-shadow: var(--shadow); padding: 16px;
}
.metric b {
  display: block; font-size: 28px; line-height: 1.2; letter-spacing: -0.03em; font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.metric span { display: block; margin-top: 8px; color: var(--muted); font-size: 13px; }
.block { padding: 32px 0; }
h2 { margin: 0 0 8px; font-size: 20px; letter-spacing: -0.02em; font-weight: 600; }
.sub { margin: 0 0 16px; color: var(--muted); font-size: 14px; }
.steps { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; }
.step {
  background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
  padding: 16px; min-height: 100%;
}
.step .n {
  font-family: var(--mono); font-size: 12px; color: var(--accent); font-weight: 500;
}
.step h3 { margin: 8px 0; font-size: 15px; font-weight: 600; }
.step p { margin: 0; color: var(--muted); font-size: 13px; }
.panel {
  background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
  box-shadow: var(--shadow); padding: 16px;
}
.tabs { display: flex; gap: 8px; margin-bottom: 16px; }
.tabs button {
  background: transparent; border: 0; border-bottom: 2px solid transparent;
  color: var(--muted); font: inherit; font-size: 14px; font-weight: 600;
  padding: 8px 4px; cursor: pointer; border-radius: 0;
}
.tabs button[aria-selected="true"] { color: var(--text); border-bottom-color: var(--accent); }
.table-scroll {
  max-height: 560px; overflow: auto; border: 1px solid var(--border); border-radius: 12px;
}
table { width: 100%; min-width: 760px; border-collapse: collapse; }
th, td { padding: 10px 12px; text-align: left; font-size: 13px; vertical-align: top; border-bottom: 1px solid var(--border); }
th {
  position: sticky; top: 0; z-index: 1; background: #F9FAFB; color: var(--muted);
  font-size: 11px; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase;
}
th.company, td.company {
  position: sticky; left: 0; z-index: 1; background: var(--surface);
  box-shadow: 1px 0 0 var(--border);
}
th.company { z-index: 2; background: #F9FAFB; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; font-family: var(--mono); font-size: 12px; }
tbody tr:hover td { background: #F9FAFB; }
tbody tr:hover td.company { background: #F9FAFB; }
td.company { min-width: 220px; }
.name { font-weight: 600; }
.slug { font-family: var(--mono); font-size: 11px; color: var(--muted); }
.note { margin: 8px 0 0; color: var(--muted); font-size: 12px; line-height: 1.45; }
.reason { margin: 8px 0 0; font-size: 13px; }
details summary { cursor: pointer; color: var(--accent); font-size: 12px; font-weight: 600; margin-top: 8px; }
.pill {
  display: inline-block; border-radius: 999px; padding: 2px 8px;
  font-size: 12px; font-weight: 600; background: var(--soft); color: #374151;
}
.pill.ok { background: #EEF2FF; color: #3730A3; }
.keyrow { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin: 0 0 8px; }
.keyrow input, .live select {
  padding: 8px 10px; border: 1px solid var(--border); border-radius: 8px;
  font: inherit; font-size: 14px; color: var(--text); background: var(--surface); min-width: 12rem;
}
.live { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 8px; }
.hint { color: var(--muted); font-size: 13px; margin: 8px 0; }
.err { color: #991B1B; font-size: 14px; font-weight: 600; }
#keycard.bad { border: 1px solid #FECACA; background: #FEF2F2; border-radius: 12px; padding: 12px; }
.spin {
  width: 16px; height: 16px; border: 2px solid var(--border); border-top-color: var(--accent);
  border-radius: 50%; animation: spin 0.7s linear infinite; display: inline-block; vertical-align: -3px;
}
@keyframes spin { to { transform: rotate(360deg); } }
.dims { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
.dims span {
  font-family: var(--mono); font-size: 12px; background: var(--soft);
  border-radius: 8px; padding: 4px 8px;
}
.frame {
  position: relative; width: 100%; background: #0A0A0A; border-radius: 12px; overflow: hidden;
  aspect-ratio: 16 / 9;
}
.frame video { position: absolute; inset: 0; width: 100%; height: 100%; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.chip {
  border: 1px solid var(--border); background: var(--surface); border-radius: 999px;
  padding: 6px 10px; font-size: 13px; color: var(--text);
}
.card {
  background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
  padding: 16px; box-shadow: var(--shadow);
}
.foot {
  display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap;
  border-top: 1px solid var(--border); padding: 24px 0 40px; color: var(--muted); font-size: 14px;
}
.foot p { margin: 0; }
@media (max-width: 900px) {
  h1 { font-size: 32px; }
  .metrics, .steps { grid-template-columns: 1fr 1fr; }
}
@media (max-width: 640px) {
  .wrap { width: min(1120px, calc(100% - 24px)); }
  .hero { padding-top: 32px; }
  h1 { font-size: 28px; }
  .metrics, .steps { grid-template-columns: 1fr; }
  .bar { padding: 8px 0; align-items: flex-start; flex-direction: column; }
}
"""

MARK = """<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
<rect x="1" y="1" width="14" height="14" rx="3" fill="#4F46E5"/>
<path d="M4.2 10.2 L6.4 8 L8.1 9.5 L11.8 5.6" fill="none" stroke="#fff" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""


def _esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _collected_label(raw: str) -> str:
    try:
        stamp = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return stamp.strftime("%-d %B %Y")
    except ValueError:
        return raw or "the committed snapshot"


def load_snapshot() -> dict:
    signals = json.loads((config.FIXTURES_DIR / "signals.json").read_text(encoding="utf-8"))
    verdicts = json.loads((config.FIXTURES_DIR / "verdicts.json").read_text(encoding="utf-8"))
    rows = []
    for company in signals["companies"]:
        verdict = verdicts[company["slug"]]
        rows.append({"company": company, "verdict": verdict, "note": CORRECTIONS.get(company["slug"], {})})
    rows.sort(key=lambda row: (-row["verdict"]["score"], row["company"]["company"].lower()))
    scores = [row["verdict"]["score"] for row in rows]
    qualified = sum(1 for row in rows if row["verdict"]["verdict"] == "qualify")
    return {
        "collected_at": signals.get("collected_at", ""),
        "collected_label": _collected_label(signals.get("collected_at", "")),
        "n": len(rows),
        "qualified": qualified,
        "distinct": len(set(scores)),
        "low": min(scores) if scores else 0,
        "high": max(scores) if scores else 0,
        "rows": rows,
    }


def _header() -> str:
    return f"""<a class="skip" href="#demo">Skip to demo</a>
<header class="topbar">
  <div class="wrap bar">
    <a class="brand" href="/">{MARK} Signal Outbound</a>
    <nav class="nav" aria-label="Product">
      <a class="quiet" href="https://github.com/rudegoat/signal-outbound">GitHub</a>
      <a class="quiet" href="https://gtm-hub-bice.vercel.app">All projects</a>
      <a class="btn" href="mailto:surajsantlaniwork@gmail.com">Request access</a>
    </nav>
  </div>
</header>"""


def _footer() -> str:
    return """<footer>
  <div class="wrap foot">
    <p>Built by Suraj Santlani — Growth &amp; GTM</p>
    <p>
      <a href="https://in.linkedin.com/in/freelancersuraj">LinkedIn</a>
      &nbsp;&middot;&nbsp;
      <a href="https://github.com/rudegoat">GitHub</a>
    </p>
  </div>
</footer>"""


def _row(row: dict) -> str:
    company = row["company"]
    verdict = row["verdict"]
    note = row["note"]
    name = note.get("display_name") or company["company"]
    qualified = verdict["verdict"] == "qualify"
    pill = f'<span class="pill {"ok" if qualified else ""}">{_esc(verdict["verdict"].title())}</span>'
    headcount = company.get("employee_count")
    head = "—" if headcount in (None, "") else _esc(headcount)
    bits = []
    if note.get("data_note"):
        bits.append(f'<p class="note">{_esc(note["data_note"])}</p>')
    if note.get("grounding_note"):
        bits.append(f'<p class="note">{_esc(note["grounding_note"])}</p>')
    signals = "".join(f"<li>{_esc(item)}</li>" for item in verdict.get("key_signals") or [])
    dims = (
        f'<div class="dims">'
        f'<span>size {_esc(verdict["size_fit"])}</span>'
        f'<span>industry {_esc(verdict["industry_fit"])}</span>'
        f'<span>motion {_esc(verdict["motion_fit"])}</span>'
        f'<span>timing {_esc(verdict["timing"])}</span>'
        f'</div>'
    )
    return f"""<tr>
      <td class="company">
        <div class="name">{_esc(name)}</div>
        <div class="slug">{_esc(company["source"])} · {_esc(company["slug"])}</div>
        {''.join(bits)}
        <details>
          <summary>Model output</summary>
          <p class="reason">{_esc(verdict.get("reasoning", ""))}</p>
          {dims}
          <ul>{signals}</ul>
        </details>
      </td>
      <td>{pill}</td>
      <td class="num">{_esc(verdict["score"])}</td>
      <td class="num">{_esc(company["sales_roles"])}</td>
      <td class="num">{_esc(company["sdr_bdr_roles"])}</td>
      <td class="num">{_esc(company["total_open_roles"])}</td>
      <td class="num">{_esc(company["sales_roles_posted_30d"])}</td>
      <td class="num">{head}</td>
    </tr>"""


def _live_options(snapshot: dict) -> str:
    options = ['<option value="">Choose a company</option>']
    for row in snapshot["rows"]:
        company = row["company"]
        name = row["note"].get("display_name") or company["company"]
        options.append(f'<option value="{_esc(company["slug"])}">{_esc(name)}</option>')
    return "\n".join(options)


def _live_payload(snapshot: dict) -> str:
    from app.corrections import prepare_live_signals
    payload = []
    for row in snapshot["rows"]:
        company = prepare_live_signals(row["company"])
        payload.append({"slug": company.get("slug"), "signals": company})
    return json.dumps(payload).replace("<", "\\u003c")


def render_page() -> str:
    snapshot = load_snapshot()
    video = (config.ROOT / "public" / "walkthrough.mp4").is_file()
    poster = (config.ROOT / "public" / "walkthrough-poster.jpg").is_file()
    hidden = "" if video else " hidden"
    src = ' src="/walkthrough.mp4"' if video else ""
    poster_attr = ' poster="/walkthrough-poster.jpg"' if poster else ""
    rows = "\n".join(_row(row) for row in snapshot["rows"])
    low_high = f'{snapshot["low"]}\u2013{snapshot["high"]}'
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Signal Outbound</title>
  <meta name="description" content="Qualify companies that are hiring sales teams, then draft a guardrailed opener.">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;display=swap" rel="stylesheet">
  <style>{CSS}</style>
</head>
<body>
{_header()}
<main>
  <div class="wrap hero">
    <p class="eyebrow">Live demo instance on demo data</p>
    <h1>Qualifies companies hiring sales teams against a written ICP.</h1>
    <p class="lede">On this snapshot, {snapshot["qualified"]} of {snapshot["n"]} qualify, with {snapshot["distinct"]} distinct scores (range {low_high}). Sample results load with no key. Nothing here sends email.</p>
    <div class="metrics">
      <div class="metric"><b>{snapshot["n"]}</b><span>Companies in the { _esc(snapshot["collected_label"]) } job-board snapshot</span></div>
      <div class="metric"><b>{snapshot["qualified"]}</b><span>Qualified by the model on that snapshot</span></div>
      <div class="metric"><b>{snapshot["distinct"]}</b><span>Distinct scores, range {low_high}</span></div>
      <div class="metric"><b>23/43</b><span>Agreement with hand labels. Precision 6/6, recall 6/26.</span></div>
    </div>
  </div>

  <section class="wrap block" aria-labelledby="how-title">
    <h2 id="how-title">How it works</h2>
    <p class="sub">Public job boards in, a rubric score and a short opener out. The ICP is a markdown file, not a hard-coded prompt buried in the UI.</p>
    <div class="steps">
      <article class="step"><div class="n">01</div><h3>Collect</h3><p>Greenhouse, Lever, and Ashby public job-board APIs. No scraping and no auth.</p></article>
      <article class="step"><div class="n">02</div><h3>Summarize</h3><p>Sales roles, SDR share, seniority, and how many were posted in the last 30 days.</p></article>
      <article class="step"><div class="n">03</div><h3>Score</h3><p>Claude on four rubric dimensions. A verdict is rejected if they do not sum to the total.</p></article>
      <article class="step"><div class="n">04</div><h3>Check</h3><p>Hand labels for all 43 companies. The harness writes exact accuracy, precision, and recall.</p></article>
      <article class="step"><div class="n">05</div><h3>Draft</h3><p>One opener, 40 words, must cite the hiring signal, banned-phrase list, no exclamation marks.</p></article>
    </div>
  </section>

  <section class="wrap block" id="demo" aria-labelledby="demo-title">
    <h2 id="demo-title">Demo</h2>
    <p class="sub">Sample results are the saved Claude verdicts for the { _esc(snapshot["collected_label"]) } snapshot. Run live scores one company again and needs the access key.</p>
    <div class="panel">
      <div class="tabs" role="tablist" aria-label="Demo mode">
        <button role="tab" id="tab-sample" aria-selected="true" aria-controls="panel-sample" tabindex="0">Sample results</button>
        <button role="tab" id="tab-live" aria-selected="false" aria-controls="panel-live" tabindex="-1">Run live</button>
      </div>
      <div id="panel-sample" role="tabpanel" aria-labelledby="tab-sample">
        <div class="table-scroll">
          <table>
            <thead>
              <tr>
                <th class="company">Company</th><th>Verdict</th><th class="num">Score</th>
                <th class="num">Sales</th><th class="num">SDR/BDR</th>
                <th class="num">Open roles</th><th class="num">30d</th><th class="num">Headcount</th>
              </tr>
            </thead>
            <tbody>
              {rows}
            </tbody>
          </table>
        </div>
      </div>
      <div id="panel-live" role="tabpanel" aria-labelledby="tab-live" hidden>
        <div id="keycard">
          <div class="keyrow">
            <span id="keystate" class="pill" aria-live="polite">Locked</span>
            <input id="access-key" type="password" autocomplete="off" spellcheck="false" placeholder="Demo access key" aria-label="Demo access key">
            <button type="button" class="btn" id="keysave">Save key</button>
          </div>
          <p id="keyhint" class="err" style="display:none" role="alert"></p>
          <p class="hint">No key? Request access: <a href="mailto:surajsantlaniwork@gmail.com">surajsantlaniwork@gmail.com</a></p>
          <p class="hint">The key stays in this browser (localStorage <span class="slug">gtm_demo_key</span>) and is sent only as the X-Webhook-Secret header.</p>
        </div>
        <div class="live">
          <label for="company-pick">Company</label>
          <select id="company-pick">{_live_options(snapshot)}</select>
          <button type="button" class="btn" id="run">Qualify</button>
        </div>
        <div id="result" aria-live="polite"></div>
      </div>
    </div>
  </section>

  <section class="wrap block" id="walkthrough"{hidden} aria-labelledby="walk-title">
    <h2 id="walk-title">Walkthrough</h2>
    <p class="sub">A short recording of the qualifier, the eval, and a draft opener.</p>
    <div class="frame">
      <video id="walkthrough-video" controls preload="metadata" playsinline{src}{poster_attr}></video>
    </div>
  </section>

  <section class="wrap block" aria-labelledby="stack-title">
    <h2 id="stack-title">Built with</h2>
    <div class="chips">
      <span class="chip">Python</span><span class="chip">FastAPI</span><span class="chip">Vercel</span>
      <span class="chip">Greenhouse API</span><span class="chip">Lever API</span><span class="chip">Ashby API</span>
      <span class="chip">Claude</span><span class="chip">pydantic</span><span class="chip">pytest</span>
    </div>
  </section>

  <section class="wrap block" aria-labelledby="limits-title">
    <h2 id="limits-title">Limits and honesty</h2>
    <div class="card">
      <p class="sub" style="margin:0">Labels hand-assigned against the written ICP by a reviewer, n=43, demo data. Against the committed verdicts: accuracy 23/43, precision 6/6, recall 6/26. Confusion matrix: true positive 6, false positive 0, false negative 20, true negative 17. Counts are exact. The model is strict: it never qualified a company the reviewer rejected, and it missed 20 the reviewer qualified.</p>
      <p class="hint">Job counts are the public-board snapshot from {_esc(snapshot["collected_label"])}, not a live crawl. On 9 December 2026 Tailscale's board listed 89 jobs against 55 in the snapshot, and Remote's Greenhouse board listed 0 against 215. Rows with a bad vendor headcount or the wrong board say so in the table. Scores were not rewritten.</p>
      <p class="hint">Live runs are capped at about 5 per IP per hour and 40 per day across visitors. With no Upstash env vars, that counter is in-memory on each serverless instance. CRM, Slack, and email writes stay off unless ENABLE_WRITES is set, and this demo has no such client either way. Openers from this snapshot were not saved; a live qualify drafts one.</p>
      <p class="hint"><a href="https://github.com/rudegoat/signal-outbound/blob/main/eval/history.md">Eval history</a> &middot; <a href="https://github.com/rudegoat/signal-outbound/blob/main/ACCURACY.md">Accuracy notes</a></p>
    </div>
  </section>
</main>
{_footer()}
<script id="sample-data" type="application/json">{_live_payload(snapshot)}</script>
<script>
const KEY_STORE = 'gtm_demo_key';
(function () {{
  const p = new URLSearchParams(location.search).get('key');
  if (p) {{ localStorage.setItem(KEY_STORE, p.trim()); history.replaceState({{}}, '', location.pathname); }}
}})();
function demoKey() {{ return (localStorage.getItem(KEY_STORE) || '').trim(); }}
function renderKeyState() {{
  const has = !!demoKey();
  const chip = document.getElementById('keystate');
  chip.textContent = has ? 'Unlocked' : 'Locked';
  chip.className = 'pill' + (has ? ' ok' : '');
  const input = document.getElementById('access-key');
  if (!input.value) input.placeholder = has ? 'Key saved in this browser' : 'Demo access key';
}}
function saveKey() {{
  const input = document.getElementById('access-key');
  const hint = document.getElementById('keyhint');
  const value = input.value.trim();
  if (!value) {{
    hint.style.display = 'block';
    hint.textContent = demoKey()
      ? 'A key is already saved in this browser. Paste a new one to replace it.'
      : 'Enter a key, then press Save key.';
    return;
  }}
  localStorage.setItem(KEY_STORE, value);
  input.value = '';
  renderKeyState();
  hint.style.display = 'none';
  hint.textContent = '';
  document.getElementById('keycard').classList.remove('bad');
}}
function showKeyError(msg) {{
  const hint = document.getElementById('keyhint');
  hint.style.display = 'block';
  hint.textContent = msg;
  document.getElementById('keycard').classList.add('bad');
  document.getElementById('access-key').focus();
}}
document.getElementById('keysave').addEventListener('click', saveKey);
document.getElementById('access-key').addEventListener('keydown', function (e) {{
  if (e.key === 'Enter') {{ e.preventDefault(); saveKey(); }}
}});
renderKeyState();

const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
function selectTab(tab) {{
  for (const item of tabs) {{
    const on = item === tab;
    item.setAttribute('aria-selected', on ? 'true' : 'false');
    item.tabIndex = on ? 0 : -1;
    document.getElementById(item.getAttribute('aria-controls')).hidden = !on;
  }}
}}
for (const [index, tab] of tabs.entries()) {{
  tab.addEventListener('click', function () {{ selectTab(tab); }});
  tab.addEventListener('keydown', function (e) {{
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    e.preventDefault();
    const next = tabs[(index + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
    selectTab(next);
    next.focus();
  }});
}}

function esc(value) {{
  return String(value == null ? '' : value).replace(/[&<>"']/g, function (ch) {{
    return {{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[ch];
  }});
}}
const LIVE = JSON.parse(document.getElementById('sample-data').textContent);
const bySlug = Object.fromEntries(LIVE.map(function (row) {{ return [row.slug, row.signals]; }}));
const out = document.getElementById('result');
document.getElementById('run').addEventListener('click', runLive);

async function runLive() {{
  const slug = document.getElementById('company-pick').value;
  const btn = document.getElementById('run');
  if (!slug || !bySlug[slug]) {{
    out.innerHTML = '<p class="err">Choose a company, then press Qualify.</p>';
    return;
  }}
  btn.disabled = true;
  out.innerHTML = '<p class="hint"><span class="spin" aria-hidden="true"></span> Scoring this company against the ICP.</p>';
  document.getElementById('keyhint').style.display = 'none';
  document.getElementById('keycard').classList.remove('bad');
  try {{
    const res = await fetch('/qualify', {{
      method: 'POST',
      headers: {{'Content-Type': 'application/json', 'X-Webhook-Secret': demoKey()}},
      body: JSON.stringify({{signals: bySlug[slug]}})
    }});
    let data = {{}};
    try {{ data = await res.json(); }} catch (e) {{ data = {{}}; }}
    const detail = typeof data.detail === 'string' ? data.detail : '';
    if (!res.ok) {{
      if (res.status === 401) {{
        const msg = 'That access key was rejected. Enter it in the access key field above and press Save key, then try again.';
        out.innerHTML = '<p class="err">' + esc(msg) + '</p>';
        showKeyError(msg);
      }} else {{
        out.innerHTML = '<p class="err">' + esc(detail || 'This run did not complete. Sample results are still on the other tab.') + '</p>';
      }}
    }} else {{
      const verdict = data.verdict || {{}};
      const ok = verdict.verdict === 'qualify';
      const signals = (verdict.key_signals || []).map(function (item) {{ return '<li>' + esc(item) + '</li>'; }}).join('');
      const openerLabel = data.opener && data.opener.source === 'template'
        ? 'Template opener (mock mode, not a model draft)'
        : 'Draft opener' + (data.opener && data.opener.flagged ? ' (flagged for review)' : '');
      const opener = data.opener && data.opener.opener
        ? '<p><b>' + esc(openerLabel) + '</b></p><p class="reason">' + esc(data.opener.opener) + '</p>'
        : (data.opener_error ? '<p class="err">' + esc(data.opener_error) + '</p>' : '');
      const writes = data.writes && data.writes.would_write
        ? '<p class="hint">' + esc(data.writes.would_write) + '</p>' : '';
      out.innerHTML = '<h2 style="margin-top:16px">' + esc(bySlug[slug].company) + ' ' +
        '<span class="pill ' + (ok ? 'ok' : '') + '">' + esc(verdict.verdict) + ' · ' + esc(verdict.score) + '/100</span></h2>' +
        '<p class="reason">' + esc(verdict.reasoning || '') + '</p>' +
        (signals ? '<ul>' + signals + '</ul>' : '') + opener + writes;
    }}
  }} catch (e) {{
    out.innerHTML = '<p class="err">The request did not finish. Check the connection and try again.</p>';
  }}
  btn.disabled = false;
}}

(function () {{
  const section = document.getElementById('walkthrough');
  if (!section || !section.hidden) return;
  fetch('/walkthrough.mp4', {{method: 'HEAD'}}).then(function (res) {{
    if (!res.ok) return;
    const video = document.getElementById('walkthrough-video');
    video.src = '/walkthrough.mp4';
    fetch('/walkthrough-poster.jpg', {{method: 'HEAD'}}).then(function (poster) {{
      if (poster.ok) video.poster = '/walkthrough-poster.jpg';
    }}).catch(function () {{}});
    section.hidden = false;
  }}).catch(function () {{}});
}})();
</script>
</body>
</html>"""


def render_not_found() -> str:
    # The 404 body must not contain the JSON key "detail". The shared CSS
    # mentions the details element, so that rule is dropped on this page.
    css = CSS.replace("details summary", "summary")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Not found — Signal Outbound</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;display=swap" rel="stylesheet">
  <style>{css}</style>
</head>
<body>
{_header()}
<main class="wrap hero">
  <h1>Page not found</h1>
  <p class="lede">That address is not part of this demo. The qualifier is on the home page.</p>
  <p><a class="btn" href="/">Back to the demo</a></p>
</main>
{_footer()}
</body>
</html>"""
