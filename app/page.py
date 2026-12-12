"""Server-rendered demo page. Sample rows come from committed real runs."""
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
[hidden] { display: none !important; }
html { scroll-behavior: smooth; scroll-padding-top: 80px; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: var(--sans);
  font-size: 16px;
  line-height: 26px;
}
a { color: var(--accent); text-decoration-thickness: 1px; text-underline-offset: 3px; }
a:hover { text-decoration-thickness: 2px; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.skip {
  position: absolute; left: 16px; top: -48px; background: var(--surface);
  padding: 8px 12px; border-radius: 8px; z-index: 30;
}
.skip:focus { top: 8px; }
.wrap {
  width: 100%;
  max-width: 1120px;
  margin-inline: auto;
  padding-left: max(24px, env(safe-area-inset-left));
  padding-right: max(24px, env(safe-area-inset-right));
}
.topbar {
  position: sticky; top: 0; z-index: 20;
  background: rgba(250, 250, 250, 0.92);
  border-bottom: 1px solid var(--border);
  backdrop-filter: blur(10px);
}
.bar {
  min-height: 64px;
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
  padding-top: 8px; padding-bottom: 8px;
}
.brand {
  display: inline-flex; align-items: center; gap: 8px;
  color: var(--text); text-decoration: none; font-weight: 600; letter-spacing: -0.01em;
  font-size: 16px; line-height: 26px;
}
.brand svg { display: block; flex: none; }
.nav { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
.nav a.quiet {
  color: var(--text); text-decoration: none; font-size: 13px; line-height: 20px; font-weight: 500;
  padding: 8px 10px; border-radius: 8px;
}
.nav a.quiet:hover { background: var(--soft); }
.btn, button.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 8px;
  border-radius: 8px; border: 1px solid transparent;
  background: var(--accent); color: var(--accent-ink);
  font: inherit; font-size: 16px; line-height: 26px; font-weight: 600;
  padding: 8px 16px; cursor: pointer; text-decoration: none;
}
.nav .btn { font-size: 13px; line-height: 20px; padding: 8px 12px; }
.btn.secondary, button.btn.secondary {
  background: transparent; color: var(--text); border-color: var(--border);
}
button.btn:disabled { opacity: 0.6; cursor: wait; }
.hero { padding: 48px 0 0; }
h1 {
  margin: 0; max-width: 16em;
  font-size: 48px; line-height: 56px; letter-spacing: -0.03em; font-weight: 600;
}
.lede { margin: 16px 0 0; max-width: 36em; color: var(--muted); font-size: 16px; line-height: 26px; }
.actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 24px; }
.metrics {
  margin-top: 32px;
  display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px;
}
.metric {
  background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
  box-shadow: var(--shadow); padding: 24px; min-width: 0;
}
.metric b {
  display: block; font-size: 28px; line-height: 36px; letter-spacing: -0.03em; font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.metric span, .small, .hint, .note, .stepper p, .slug, th, .tip, .choice span {
  font-size: 13px; line-height: 20px;
}
.metric span { display: block; margin-top: 8px; color: var(--muted); }
.section { margin-top: 96px; }
h2 { margin: 0 0 24px; font-size: 28px; line-height: 36px; letter-spacing: -0.02em; font-weight: 600; }
h3 { margin: 0; font-size: 16px; line-height: 26px; font-weight: 600; }
.stepper {
  list-style: none; margin: 0; padding: 0;
  display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 16px;
}
.stepper li { min-width: 0; position: relative; padding-top: 0; }
.stepper .n {
  display: inline-flex; align-items: center; justify-content: center;
  width: 28px; height: 28px; border-radius: 999px;
  background: var(--soft); color: var(--accent);
  font-size: 13px; line-height: 20px; font-weight: 600; margin-bottom: 12px;
}
.stepper p { margin: 8px 0 0; color: var(--muted); }
.panel {
  background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
  box-shadow: var(--shadow); padding: 24px;
  display: flex; flex-direction: column; gap: 24px; min-width: 0;
}
.panel > *, .table-card, .table-scroll, .stack { min-width: 0; max-width: 100%; }
.panel h2 { margin: 0; }
.tabs {
  display: inline-flex; align-items: center; gap: 4px; padding: 4px;
  background: var(--soft); border-radius: 12px; max-width: 100%; flex-wrap: wrap;
}
.tabs button {
  border: 1px solid transparent; background: transparent; color: var(--text);
  font: inherit; font-size: 13px; line-height: 20px; font-weight: 600;
  padding: 8px 12px; border-radius: 8px; cursor: pointer;
  display: inline-flex; align-items: center; gap: 8px;
}
.tabs button[aria-selected="true"] { background: var(--accent); color: var(--accent-ink); }
.tabs button.ghost[aria-selected="true"] {
  background: var(--surface); color: var(--text); border-color: var(--border);
}
.badge {
  font-size: 11px; line-height: 16px; font-weight: 600;
  background: var(--accent); color: var(--accent-ink);
  border-radius: 999px; padding: 2px 6px;
}
.tabs button[aria-selected="true"] .badge { background: rgba(255, 255, 255, 0.22); color: var(--accent-ink); }
.stack { display: flex; flex-direction: column; gap: 24px; min-width: 0; }
.choice { display: flex; flex-wrap: wrap; gap: 8px; }
.choice label {
  display: inline-flex; align-items: center; gap: 8px;
  border: 1px solid var(--border); border-radius: 8px; padding: 8px 12px;
  font-size: 13px; line-height: 20px; font-weight: 600; background: var(--surface); cursor: pointer;
}
.field { display: flex; flex-direction: column; gap: 8px; min-width: 0; }
.field > span, .check { font-size: 13px; line-height: 20px; font-weight: 600; }
.check { display: flex; align-items: center; gap: 8px; font-weight: 500; }
.control { display: flex; gap: 8px; align-items: center; min-width: 0; }
.control input, .field input[type="text"] {
  flex: 1; min-width: 0; width: 100%;
  padding: 8px 12px; border: 1px solid var(--border); border-radius: 8px;
  font: inherit; font-size: 16px; line-height: 26px; color: var(--text); background: var(--surface);
}
.info {
  width: 28px; height: 28px; flex: none; border-radius: 999px;
  border: 1px solid var(--border); background: var(--surface); color: var(--text);
  font: italic 13px/20px var(--sans); font-weight: 600; cursor: pointer; padding: 0;
}
.tip {
  border: 1px solid var(--border); border-radius: 12px; padding: 16px;
  max-width: min(380px, calc(100vw - 48px));
  background: var(--surface); color: var(--text);
  box-shadow: var(--shadow);
}
.tip strong { display: block; margin-bottom: 8px; font-size: 16px; line-height: 26px; }
.tip ol { margin: 0 0 8px; padding-left: 18px; }
.tip li { margin: 0 0 6px; }
.tip p { margin: 0; }
.table-card {
  border: 1px solid var(--border); border-radius: 12px; background: var(--surface);
  padding: 24px; min-width: 0;
  display: flex; flex-direction: column; gap: 16px;
}
.table-scroll { max-width: 100%; max-height: 480px; overflow: auto; margin: 0 -8px; padding: 0 8px; }
table { width: 100%; min-width: 720px; border-collapse: collapse; }
th, td {
  padding: 10px 12px; text-align: left; vertical-align: top;
  border-bottom: 1px solid var(--border); font-size: 13px; line-height: 20px;
}
th {
  position: sticky; top: 0; z-index: 1; background: #F9FAFB; color: var(--muted);
  font-size: 11px; line-height: 16px; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase;
}
th.company, td.company {
  position: sticky; left: 0; z-index: 1; background: var(--surface);
  box-shadow: 1px 0 0 var(--border); min-width: 180px;
}
th.company { z-index: 2; background: #F9FAFB; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; font-family: var(--mono); }
tbody tr:hover td { background: #F9FAFB; }
.name { font-weight: 600; }
.slug { font-family: var(--mono); color: var(--muted); }
.note { margin: 0; color: var(--muted); }
.reason { margin: 0; }
.more summary { cursor: pointer; color: var(--accent); font-size: 13px; line-height: 20px; font-weight: 600; }
.more p, .more li { font-size: 13px; line-height: 20px; }
.pill {
  display: inline-block; border-radius: 999px; padding: 2px 8px;
  font-size: 12px; line-height: 18px; font-weight: 600; background: var(--soft); color: #374151;
}
.pill.ok { background: #EEF2FF; color: #3730A3; }
.err { color: #991B1B; font-size: 13px; line-height: 20px; font-weight: 600; margin: 0; }
.spin {
  width: 16px; height: 16px; border: 2px solid var(--border); border-top-color: var(--accent);
  border-radius: 50%; animation: spin 0.7s linear infinite; display: inline-block; vertical-align: -3px;
}
@keyframes spin { to { transform: rotate(360deg); } }
.dims { display: flex; flex-wrap: wrap; gap: 8px; }
.dims span {
  font-family: var(--mono); font-size: 12px; line-height: 18px; background: var(--soft);
  border-radius: 8px; padding: 4px 8px;
}
.result {
  border: 1px solid var(--border); border-radius: 12px; padding: 24px;
  display: flex; flex-direction: column; gap: 12px;
}
.result p, .result ul { margin: 0; }
.frame {
  position: relative; width: 100%; background: #0A0A0A; border-radius: 12px; overflow: hidden;
  aspect-ratio: 16 / 9;
}
.frame video { position: absolute; inset: 0; width: 100%; height: 100%; }
.foot {
  display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap;
  border-top: 1px solid var(--border); margin-top: 96px; padding: 24px 0 48px;
  color: var(--muted); font-size: 13px; line-height: 20px;
}
.foot p { margin: 0; }
@media (max-width: 900px) {
  .metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .stepper { grid-template-columns: 1fr; gap: 20px; }
}
@media (max-width: 767px) {
  .wrap {
    padding-left: max(16px, env(safe-area-inset-left));
    padding-right: max(16px, env(safe-area-inset-right));
  }
  h1 { font-size: 34px; line-height: 40px; }
  .hero { padding-top: 32px; }
  .section { margin-top: 64px; }
  .foot { margin-top: 64px; }
  .metrics { grid-template-columns: 1fr; }
  .bar { align-items: flex-start; }
}
"""

MARK = """<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true">
<rect x="1" y="1" width="14" height="14" rx="3" fill="#4F46E5"/>
<path d="M4.2 10.2 L6.4 8 L8.1 9.5 L11.8 5.6" fill="none" stroke="#fff" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""

SCRIPT = r"""
<script>
const ACCESS_STORE = 'gtm_demo_key';
const ANTHROPIC_STORE = 'gtm_anthropic_key';
const REMEMBER_STORE = 'gtm_demo_remember';

function esc(value) {
  return String(value == null ? '' : value).replace(/[&<>"']/g, function (ch) {
    return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch];
  });
}

function normalizeDomain(raw) {
  const text = String(raw || '').trim();
  if (!text || /\s/.test(text) || text.length > 500) return null;
  if (text.indexOf('\\') !== -1 || text.indexOf('//') === 0) return null;
  let candidate = text;
  if (!/^[a-zA-Z][a-zA-Z0-9+.-]*:\/\//.test(candidate)) candidate = 'https://' + candidate;
  let url;
  try { url = new URL(candidate); } catch (err) { return null; }
  if (url.username || url.password) return null;
  if (url.protocol !== 'http:' && url.protocol !== 'https:') return null;
  const host = url.hostname.toLowerCase().replace(/\.$/, '');
  if (!/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/.test(host)) return null;
  return 'https://' + host;
}

function authMode() {
  const picked = document.querySelector('input[name="auth"]:checked');
  return picked ? picked.value : 'demo';
}

function syncAuth() {
  const own = authMode() === 'own';
  document.getElementById('own-key-field').hidden = !own;
  document.getElementById('demo-key-field').hidden = own;
}

function persistKeys() {
  const remember = document.getElementById('remember').checked;
  if (!remember) {
    localStorage.removeItem(ACCESS_STORE);
    localStorage.removeItem(ANTHROPIC_STORE);
    localStorage.removeItem(REMEMBER_STORE);
    return;
  }
  localStorage.setItem(REMEMBER_STORE, '1');
  const access = document.getElementById('access-key').value.trim();
  const anthropic = document.getElementById('anthropic-key').value.trim();
  if (access) localStorage.setItem(ACCESS_STORE, access);
  if (anthropic) localStorage.setItem(ANTHROPIC_STORE, anthropic);
}

function loadRemembered() {
  if (localStorage.getItem(REMEMBER_STORE) !== '1') return;
  document.getElementById('remember').checked = true;
  const access = localStorage.getItem(ACCESS_STORE) || '';
  const anthropic = localStorage.getItem(ANTHROPIC_STORE) || '';
  if (access) document.getElementById('access-key').value = access;
  if (anthropic) document.getElementById('anthropic-key').value = anthropic;
  if (!access && anthropic) {
    const own = document.querySelector('input[name="auth"][value="own"]');
    if (own) own.checked = true;
  }
}

(function () {
  const params = new URLSearchParams(location.search);
  const fromLink = (params.get('key') || '').trim();
  if (fromLink) history.replaceState({}, '', location.pathname + location.hash);
  loadRemembered();
  if (fromLink) {
    document.getElementById('access-key').value = fromLink;
    const demo = document.querySelector('input[name="auth"][value="demo"]');
    if (demo) demo.checked = true;
  }
  syncAuth();
})();

document.getElementById('remember').addEventListener('change', persistKeys);
for (const input of document.querySelectorAll('input[name="auth"]')) {
  input.addEventListener('change', syncAuth);
}

const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
function selectTab(tab) {
  for (const item of tabs) {
    const on = item === tab;
    item.setAttribute('aria-selected', on ? 'true' : 'false');
    item.tabIndex = on ? 0 : -1;
    document.getElementById(item.getAttribute('aria-controls')).hidden = !on;
  }
}
for (const [index, tab] of tabs.entries()) {
  tab.addEventListener('click', function () { selectTab(tab); });
  tab.addEventListener('keydown', function (e) {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    e.preventDefault();
    const next = tabs[(index + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length];
    selectTab(next);
    next.focus();
  });
}

const tryLive = document.getElementById('try-live');
if (tryLive) {
  tryLive.addEventListener('click', function () {
    selectTab(document.getElementById('tab-live'));
    const field = document.getElementById('company-domain');
    if (field) field.focus();
  });
}

function formatWhen(iso) {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  return date.toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
}

const form = document.getElementById('live-form');
const out = document.getElementById('result');
const domainError = document.getElementById('domain-error');

function showDomainError(message) {
  domainError.hidden = !message;
  domainError.textContent = message || '';
}

form.addEventListener('submit', function (event) {
  event.preventDefault();
  runLive();
});

async function runLive() {
  const input = document.getElementById('company-domain');
  const btn = document.getElementById('run');
  const normalized = normalizeDomain(input.value);
  if (!normalized) {
    showDomainError(input.value.trim()
      ? "That doesn't look like a domain or URL. Try tailscale.com or https://tailscale.com."
      : 'Enter a company domain, such as tailscale.com.');
    input.focus();
    return;
  }
  showDomainError('');
  const host = new URL(normalized).hostname;
  input.value = host;
  const own = authMode() === 'own';
  const anthropic = document.getElementById('anthropic-key').value.trim();
  const access = document.getElementById('access-key').value.trim();
  if (own && !/^[\x21-\x7e]{20,200}$/.test(anthropic)) {
    out.innerHTML = '<p class="err" role="alert">' + esc(anthropic
      ? "That Anthropic key doesn't look valid. Paste the key from the console."
      : 'Add your Anthropic API key, or switch to the demo access key.') + '</p>';
    document.getElementById('anthropic-key').focus();
    return;
  }
  persistKeys();
  const headers = {'Content-Type': 'application/json'};
  if (own) headers['X-Anthropic-Key'] = anthropic;
  else if (access) headers['X-Webhook-Secret'] = access;
  btn.disabled = true;
  btn.textContent = 'Running…';
  out.innerHTML = '<p class="status"><span class="spin" aria-hidden="true"></span> Scoring this company against the ICP.</p>';
  try {
    const res = await fetch('/qualify', {
      method: 'POST',
      headers: headers,
      body: JSON.stringify({domain: normalized})
    });
    let data = {};
    try { data = await res.json(); } catch (err) { data = {}; }
    const detail = typeof data.detail === 'string' ? data.detail : '';
    if (!res.ok) {
      const msg = res.status === 401
        ? 'That access key was rejected. Check the demo access key, or switch to your own Anthropic key.'
        : (detail || 'This run did not complete. Sample results are still on the other tab.');
      out.innerHTML = '<p class="err" role="alert">' + esc(msg) + '</p>';
    } else {
      out.innerHTML = renderResult(data, host);
    }
  } catch (err) {
    out.innerHTML = '<p class="err" role="alert">The request did not finish. Check the connection and try again.</p>';
  }
  btn.disabled = false;
  btn.textContent = 'Run live';
}

function renderResult(data, host) {
  const verdict = data.verdict || {};
  const run = data.run || {};
  const ok = verdict.verdict === 'qualify';
  const when = formatWhen(run.collected_at);
  let mode = 'Scored from the signals for this request.';
  if (run.mode === 'live') {
    mode = 'Scored just now from the public ' + (run.source || 'job') + ' board' + (when ? ' (' + when + ').' : '.');
  } else if (run.mode === 'snapshot') {
    mode = 'Score from the saved model run' + (when ? ' on ' + when : '') + '. Job counts are that snapshot, not a new crawl.';
  }
  const signals = (verdict.key_signals || []).map(function (item) {
    return '<li>' + esc(item) + '</li>';
  }).join('');
  const openerLabel = data.opener && data.opener.source === 'template'
    ? 'Template opener (mock mode, not a model draft)'
    : 'Draft opener' + (data.opener && data.opener.flagged ? ' (flagged for review)' : '');
  const opener = data.opener && data.opener.opener
    ? '<p><b>' + esc(openerLabel) + '</b></p><p class="reason">' + esc(data.opener.opener) + '</p>'
    : (data.opener_error ? '<p class="err">' + esc(data.opener_error) + '</p>' : '');
  const writes = data.writes && data.writes.would_write
    ? '<p class="small">' + esc(data.writes.would_write) + '</p>' : '';
  const counts = (run.total_open_roles != null)
    ? '<p class="small">Open roles ' + esc(run.total_open_roles)
      + ' · sales ' + esc(run.sales_roles)
      + ' · SDR/BDR ' + esc(run.sdr_bdr_roles)
      + ' · posted in 30 days ' + esc(run.sales_roles_posted_30d) + '</p>'
    : '';
  return '<div class="result"><p><b>' + esc(run.company || host) + '</b> '
    + '<span class="pill ' + (ok ? 'ok' : '') + '">' + esc(verdict.verdict || '') + ' · ' + esc(verdict.score) + '/100</span></p>'
    + '<p class="small">Using ' + esc(run.domain || ('https://' + host)) + '. ' + esc(mode) + '</p>'
    + counts
    + '<p class="reason">' + esc(verdict.reasoning || '') + '</p>'
    + (signals ? '<ul>' + signals + '</ul>' : '')
    + opener + writes + '</div>';
}

(function () {
  const section = document.getElementById('walkthrough');
  if (!section || !section.hidden) return;
  fetch('/walkthrough.mp4', {method: 'HEAD'}).then(function (res) {
    if (!res.ok) return;
    const video = document.getElementById('walkthrough-video');
    video.src = '/walkthrough.mp4';
    fetch('/walkthrough-poster.jpg', {method: 'HEAD'}).then(function (poster) {
      if (poster.ok) video.poster = '/walkthrough-poster.jpg';
    }).catch(function () {});
    section.hidden = false;
    const watch = document.getElementById('watch-walkthrough');
    if (watch) watch.hidden = false;
  }).catch(function () {});
})();
</script>
"""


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


def load_recheck() -> dict | None:
    path = config.FIXTURES_DIR / "realtime-2026-12-12.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if not data.get("companies"):
        return None
    return data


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
        bits.append(f"<p>{_esc(note['data_note'])}</p>")
    if note.get("grounding_note"):
        bits.append(f"<p>{_esc(note['grounding_note'])}</p>")
    signals = "".join(f"<li>{_esc(item)}</li>" for item in verdict.get("key_signals") or [])
    dims = (
        f'<div class="dims">'
        f"<span>size {_esc(verdict['size_fit'])}</span>"
        f"<span>industry {_esc(verdict['industry_fit'])}</span>"
        f"<span>motion {_esc(verdict['motion_fit'])}</span>"
        f"<span>timing {_esc(verdict['timing'])}</span>"
        f"</div>"
    )
    return f"""<tr>
      <td class="company">
        <div class="name">{_esc(name)}</div>
        <div class="slug">{_esc(company["source"])} · {_esc(company["slug"])}</div>
        <details class="more">
          <summary>Notes</summary>
          {''.join(bits)}
          <p>{_esc(verdict.get("reasoning", ""))}</p>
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


def _recheck_block(data: dict | None) -> str:
    if not data:
        return ""
    body = []
    notes = []
    for company in data["companies"]:
        body.append(
            "<tr>"
            f'<td class="company"><div class="name">{_esc(company.get("company"))}</div>'
            f'<div class="slug">{_esc(company.get("source"))} · {_esc(company.get("slug"))}</div></td>'
            f'<td class="num">{_esc(company.get("total_open_roles"))}</td>'
            f'<td class="num">{_esc(company.get("sales_roles"))}</td>'
            f'<td class="num">{_esc(company.get("sdr_bdr_roles"))}</td>'
            f'<td class="num">{_esc(company.get("sales_roles_posted_30d"))}</td>'
            "</tr>"
        )
        if company.get("identity_note"):
            notes.append(f"<li>{_esc(company['identity_note'])}</li>")
    note_html = ""
    if notes:
        note_html = (
            '<details class="more"><summary>How the Ashby names were checked</summary>'
            f"<ul>{''.join(notes)}</ul></details>"
        )
    return f"""<div class="table-card">
      <div>
        <h3>{_esc(data.get("label") or "Real run")}</h3>
        <p class="note">{_esc(data.get("note") or "")}</p>
      </div>
      <div class="table-scroll">
        <table>
          <thead>
            <tr>
              <th class="company">Company</th>
              <th class="num">Open roles</th>
              <th class="num">Sales</th>
              <th class="num">SDR/BDR</th>
              <th class="num">30d</th>
            </tr>
          </thead>
          <tbody>
            {''.join(body)}
          </tbody>
        </table>
      </div>
      {note_html}
    </div>"""


def render_page() -> str:
    snapshot = load_snapshot()
    recheck = load_recheck()
    video = (config.ROOT / "public" / "walkthrough.mp4").is_file()
    poster = (config.ROOT / "public" / "walkthrough-poster.jpg").is_file()
    hidden = "" if video else " hidden"
    watch_hidden = "" if video else " hidden"
    src = ' src="/walkthrough.mp4"' if video else ""
    poster_attr = ' poster="/walkthrough-poster.jpg"' if poster else ""
    rows = "\n".join(_row(row) for row in snapshot["rows"])
    low_high = f'{snapshot["low"]}\u2013{snapshot["high"]}'
    recheck_html = _recheck_block(recheck)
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
  <section class="hero">
    <div class="wrap">
      <h1>Qualifies companies hiring sales teams.</h1>
      <p class="lede">Public job boards in, one rubric score and a short opener out.</p>
      <div class="actions">
        <a class="btn" href="#demo" id="try-live">Try it live</a>
        <a class="btn secondary" href="#walkthrough" id="watch-walkthrough"{watch_hidden}>Watch walkthrough</a>
      </div>
      <div class="metrics">
        <div class="metric"><b>{snapshot["n"]}</b><span>Companies in the {_esc(snapshot["collected_label"])} snapshot</span></div>
        <div class="metric"><b>{snapshot["qualified"]} of {snapshot["n"]}</b><span>Qualified by the model on that snapshot</span></div>
        <div class="metric"><b>{snapshot["distinct"]}</b><span>{snapshot["distinct"]} distinct scores, range {low_high}</span></div>
        <div class="metric"><b>23/43</b><span>accuracy. Precision 6/6, recall 6/26, false negative 20.</span></div>
      </div>
    </div>
  </section>

  <section class="section" aria-labelledby="how-title">
    <div class="wrap">
      <h2 id="how-title">How it works</h2>
      <ol class="stepper">
        <li><div class="n">1</div><h3>Collect</h3><p>Public Greenhouse, Lever, and Ashby boards.</p></li>
        <li><div class="n">2</div><h3>Summarize</h3><p>Sales roles, SDR share, and posts from the last 30 days.</p></li>
        <li><div class="n">3</div><h3>Score</h3><p>Four rubric dimensions that have to sum to the total.</p></li>
        <li><div class="n">4</div><h3>Check</h3><p>Hand labels on 43 companies. Accuracy 23/43.</p></li>
        <li><div class="n">5</div><h3>Draft</h3><p>One opener, at most 40 words, citing the signal.</p></li>
      </ol>
    </div>
  </section>

  <section class="section" id="demo" aria-labelledby="demo-title">
    <div class="wrap">
      <div class="panel">
        <h2 id="demo-title">Demo</h2>
        <div class="tabs" role="tablist" aria-label="Demo mode">
          <button role="tab" id="tab-live" aria-selected="true" aria-controls="panel-live" tabindex="0">Run live <span class="badge">Try it live</span></button>
          <button role="tab" class="ghost" id="tab-sample" aria-selected="false" aria-controls="panel-sample" tabindex="-1">Sample results</button>
        </div>
        <div id="panel-live" role="tabpanel" aria-labelledby="tab-live">
          <form id="live-form" class="stack" action="/qualify" method="post" novalidate>
            <div class="choice" role="radiogroup" aria-label="Which key to use">
              <label><input type="radio" name="auth" value="demo" checked> Demo access key</label>
              <label><input type="radio" name="auth" value="own"> Use your own keys</label>
            </div>
            <div class="field" id="demo-key-field">
              <span id="access-label">Demo access key</span>
              <div class="control">
                <input id="access-key" type="password" autocomplete="off" spellcheck="false" placeholder="Demo access key" aria-labelledby="access-label">
                <button type="button" class="info" popovertarget="tip-access" aria-label="How to get a demo access key">i</button>
              </div>
            </div>
            <div class="field" id="own-key-field" hidden>
              <span id="anthropic-label">Anthropic API key</span>
              <div class="control">
                <input id="anthropic-key" type="password" autocomplete="off" spellcheck="false" placeholder="sk-ant-..." aria-labelledby="anthropic-label">
                <button type="button" class="info" popovertarget="tip-anthropic" aria-label="How to create an Anthropic API key">i</button>
              </div>
            </div>
            <label class="check"><input type="checkbox" id="remember"> Remember on this device</label>
            <div class="field">
              <label for="company-domain">Company domain</label>
              <input id="company-domain" name="domain" type="text" inputmode="url" spellcheck="false" autocapitalize="none" autocomplete="url" value="tailscale.com" placeholder="tailscale.com">
              <p id="domain-error" class="err" role="alert" hidden></p>
            </div>
            <div><button type="submit" class="btn" id="run">Run live</button></div>
            <div id="result" aria-live="polite"></div>
          </form>
        </div>
        <div id="panel-sample" role="tabpanel" aria-labelledby="tab-sample" hidden>
          <div class="stack">
            {recheck_html}
            <div class="table-card">
              <div>
                <h3>Real run on {_esc(snapshot["collected_label"])}</h3>
                <p class="note">Saved model scores on the public job-board snapshot. Counts were not rewritten. Open a row for the model text and any correction.</p>
              </div>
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
          </div>
        </div>
        <p class="note">Labels hand-assigned against the written ICP by a reviewer, n=43, demo data. 6 of 43 qualify, with {snapshot["distinct"]} distinct scores (range {low_high}). accuracy 23/43, precision 6/6, recall 6/26, false negative 20. Live runs send no email and write no CRM record.</p>
      </div>
    </div>
  </section>

  <section class="section" id="walkthrough"{hidden} aria-labelledby="walk-title">
    <div class="wrap">
      <h2 id="walk-title">Walkthrough</h2>
      <div class="frame">
        <video id="walkthrough-video" controls preload="metadata" playsinline{src}{poster_attr}></video>
      </div>
    </div>
  </section>
</main>
{_footer()}
<div id="tip-access" popover class="tip" role="dialog" aria-label="Demo access key">
  <strong>Demo access key</strong>
  <ol>
    <li>This key is issued by Suraj Santlani.</li>
    <li>Request one at <a href="mailto:surajsantlaniwork@gmail.com">surajsantlaniwork@gmail.com</a>.</li>
    <li>It uses Suraj's model key, so live runs stay capped at about 5 an hour and 40 a day.</li>
  </ol>
  <p>The key is sent only with this request, never stored server-side or logged. It may stay in this browser's localStorage only if you tick Remember on this device.</p>
</div>
<div id="tip-anthropic" popover class="tip" role="dialog" aria-label="Anthropic API key">
  <strong>Anthropic API key</strong>
  <ol>
    <li>Open <a href="https://console.anthropic.com/settings/keys">console.anthropic.com/settings/keys</a>.</li>
    <li>Sign in, then choose Create Key. Copy the key into the field here.</li>
    <li>API access is prepaid. Add credits under the console billing settings. This demo calls Claude Haiku and caps each reply at 1024 tokens.</li>
    <li>Console keys are not split by endpoint. A standard key is enough. Set a spend limit in the console if you want a ceiling. This demo only calls the Messages API.</li>
  </ol>
  <p>The key is sent only with this request, never stored server-side or logged. It may stay in this browser's localStorage only if you tick Remember on this device.</p>
</div>
{SCRIPT}
</body>
</html>"""


def render_not_found() -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Not found — Signal Outbound</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;display=swap" rel="stylesheet">
  <style>{CSS}</style>
</head>
<body>
{_header()}
<main class="hero">
  <div class="wrap">
    <h1>Page not found</h1>
    <p class="lede">That address is not part of this demo. The qualifier is on the home page.</p>
    <p class="actions"><a class="btn" href="/">Back to the demo</a></p>
  </div>
</main>
{_footer()}
</body>
</html>"""
