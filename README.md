# signal-outbound

[![ci](https://github.com/rudegoat/signal-outbound/actions/workflows/ci.yml/badge.svg)](https://github.com/rudegoat/signal-outbound/actions/workflows/ci.yml)

Signal-based outbound qualification: hiring signals from three public ATS platforms → rubric-scored LLM verdicts against a written ICP → a hand-labelled eval of those verdicts → guardrailed openers. No email is ever sent by this repo.

> 🌐 **Live demo instance on demo data:** [signal-outbound.vercel.app](https://signal-outbound.vercel.app) — a committed snapshot collected from the real public job-board APIs; Qualify calls the model. 🎥 **Demo video:** _Loom coming soon_

## The idea

Scenario: we sell a (fictional) sales-engagement platform. The strongest buying signal is public: **companies hiring SDR/BDR teams are about to buy sales tooling.** Greenhouse, Lever and Ashby expose each company's public job board as free JSON — no scraping, no vendor, no auth.

Ashby matters more than it sounds: Greenhouse and Lever skew enterprise, while mid-market startups — exactly the ICP band — post on Ashby. Adding it roughly doubled board coverage when probing candidates.

```mermaid
flowchart TD
    GH["Greenhouse"] --> COL
    LV["Lever"] --> COL
    AS["Ashby<br/>mid-market coverage"] --> COL
    FIRM["Firmographics<br/>headcount, industry"] --> COL

    COL["Collector<br/>sales roles, SDR share, seniority mix,<br/>postings in last 30 days, hiring ratio"] --> Q

    Q["LLM qualifier<br/>scores 4 dimensions against config/icp.md"] --> SUM{"Do the dimensions<br/>sum to the total?"}
    SUM -->|"no - retry"| Q
    SUM -->|yes| VERDICT{"Qualified?"}

    VERDICT -->|no| REJ["Logged with reasoning"]
    VERDICT -->|yes| OP["Opener generation"]
    OP --> GUARD{"Guardrails<br/>40 words, cites the signal,<br/>no banned phrases"}
    GUARD -->|"violation - regenerate"| OP
    GUARD -->|pass| CSV["qualified.csv + openers.csv"]

    HUMAN["Human labels<br/>eval/eval_set.json<br/>43 companies"] --> EVAL
    Q -.->|verdicts| EVAL["Eval harness<br/>23/43 accuracy<br/>eval/history.md"]
```

## What makes this not a toy

- **The eval harness is the point.** `eval/eval_set.json` holds a reviewer's qualify/reject label and a `label_reason` for all 43 companies, decided from `config/icp.md` and the committed job-board snapshot. `python -m eval.eval` scores the committed verdicts in `fixtures/verdicts.json` (prompt `v4-rubric`; the same file `MOCK=true` uses) and writes `eval/history.md`. Labels hand-assigned against the written ICP by a reviewer, n=43, demo data. On that run the qualifier agrees with **23/43** labels (accuracy), precision is **6/6**, recall is **6/26**. Confusion matrix: true positive 6, false positive 0, false negative 20, true negative 17. The model never qualified a company the reviewer rejected, and it missed 20 companies the reviewer qualified. Counts are exact, not rounded. Boundary calls are listed in `eval/history.md`.
- **The qualifier discriminates.** Tailscale scores 82 (dedicated SDR hiring, recent postings). A row the snapshot called Community Health Systems scores 0 because that board had zero sales roles. The vendor headcount on that row (24,711) does not match the company's 10-K (about 57,000 at 31 December 2025), and the Greenhouse slug was a 404 when rechecked on 9 December 2026, so the demo no longer presents 24.7k as a fact. See `ACCURACY.md`.
- **Rubric scoring, because a single number collapses.** The first prompt returned the identical score of 15 for twelve different companies, which makes ranking and eval meaningless. The model now scores four dimensions separately and a validator rejects output where they don't sum to the reported total — it has to show its work. Result: 29 distinct scores across 43 companies.
- **Recency is part of the signal.** A six-month-old open req is much weaker evidence than one posted last week, so `sales_roles_posted_30d` is computed explicitly rather than left for the model to infer.
- **Openers have hard guardrails:** ≤40 words, must concretely reference the hiring signal, banned-phrase list (`config/banned.txt`), no exclamation marks. Violations regenerate with the violation named; persistent failures are flagged for human review, never silently shipped.
- **ICP is config, not code.** Swap `config/icp.md` and `config/companies.yaml` for your product and market; nothing else changes.
- **Live APIs, honest failure modes.** Dead board slugs are reported, not fatal; schema-violating LLM output retries with the validation error fed back. The web demo serves the committed snapshot of that collection.

## Observed metrics

| Metric | Value |
|---|---|
| Companies on the watchlist | 43 in the committed 2 August 2026 snapshot. A later check found wrong boards and vendor headcounts; the demo labels them. See `ACCURACY.md`. |
| ATS sources | Greenhouse, Lever, Ashby (Ashby ~doubled mid-market coverage) |
| Score dispersion | 29 distinct scores across 43 companies, range 0–82 |
| Before the rubric | 12 companies shared the identical score of 15 |
| Qualified by the model on this snapshot | 6 of 43 |
| Hand labels: qualify | 26 of 43 |
| Hand labels: reject | 17 of 43 |
| Agreement with hand labels | accuracy 23/43, precision 6/6, recall 6/26 |
| Rubric enforcement | verdicts whose four dimensions don't sum to the reported score are rejected and retried |
| Qualification cost | ~$0.01 per company on Haiku |

## Quickstart (mock mode — zero keys)

```bash
git clone https://github.com/rudegoat/signal-outbound
cd signal-outbound && python -m venv .venv && . .venv/Scripts/activate
pip install -r requirements.txt
pytest -q
MOCK=true python -m app.runner        # fixture signals + canned verdicts
```

## Real mode

```bash
cp .env.example .env                  # Anthropic key
python -m app.runner                  # collect live -> qualify -> openers -> CSVs
python -m eval.eval                   # score committed verdicts vs hand labels; writes eval/history.md
python -m app.main                    # web demo (gated). /docs stays off unless ENABLE_DOCS=true
```

Live runs (`POST /qualify` and `POST /collect`) accept either the demo access key (`WEBHOOK_SECRET`, sent as `X-Webhook-Secret`) or the visitor's own Anthropic key for that request only (`X-Anthropic-Key` or `anthropic_api_key` in the JSON body). A visitor key is used instead of `ANTHROPIC_API_KEY`, is never logged or stored, and is capped at 20 runs per IP per hour. It does not consume the owner's daily cap. The demo access key uses the owner's key and the tighter caps: `DEMO_RATE_PER_HOUR` (default 5 per IP) and `DEMO_DAILY_CAP` (default 40 across every visitor). Counters are in-memory on each serverless instance unless `UPSTASH_REDIS_REST_URL` and `UPSTASH_REDIS_REST_TOKEN` are set. `ENABLE_WRITES` defaults off. This repo does not create CRM records or post to Slack; a live result says `would write: ...` instead. LLM calls use at most 1024 output tokens. A company website field accepts a bare domain, a www host, or a full URL; the server adds `https://` and drops the path.

A walkthrough video is optional. Commit it at `public/walkthrough.mp4` (served at `/walkthrough.mp4`). An optional poster is `public/walkthrough-poster.jpg`. The section stays hidden until that file exists.

### Labelling the eval set

```bash
python -m eval.label      # walk the companies one at a time, one keypress each
python -m eval.eval       # score committed verdicts; writes eval/history.md
```

`eval.label` shows each company's hiring signals and takes `q` (qualify),
`r` (reject) or `s` (skip), saving after every answer so it can be resumed.
Labels hand-assigned against the written ICP by a reviewer, n=43, demo data.
`python -m eval.eval` scores `fixtures/verdicts.json` against them and writes
`eval/history.md` (date, commit, exact accuracy/precision/recall, confusion matrix, misses).
Pass `--live` to call the model instead of the committed verdicts.

The 20 misses, where the reviewer said qualify and the committed verdict says reject:

- Abnormal Security
- Airlock Digital
- Amplitude
- Carta
- ClickUp
- Culture Amp
- Delinea
- Grafana Labs
- Greenhouse
- Hightouch
- Iterable
- Kong
- Mercury
- Outreach
- Pigment
- Plaid
- Pleo
- Postman
- Profound
- Vanta

No committed qualify verdict disagreed with a reject label.

## Tools and APIs used

| Layer | What |
|---|---|
| Signal sources | Greenhouse Job Board API, Lever Postings API, Ashby Job Board API — all public, no auth, no scraping |
| LLM | Anthropic Claude API (Messages) — `claude-haiku-4-5` by default |
| Schema enforcement | pydantic, including a validator that rejects verdicts whose dimensions don't sum to the reported score |
| Firmographics | Headcount and industry fields on `config/companies.yaml`. The collector does not call an enrichment API. |
| Config | YAML watchlist and a Markdown ICP the revenue team can edit |
| Key libraries | httpx, pydantic, PyYAML, python-dotenv |
| Language / runtime | Python 3.11+, FastAPI, Uvicorn |
| Hosting | Vercel serverless functions |
| CI | GitHub Actions (tests on push, scheduled health check) |
| Testing | pytest — full suite runs offline with no API keys |

Qualification costs about $0.01 per company. No email is ever sent — output is
CSV and a web view.

## License

MIT
