# signal-outbound

[![ci](https://github.com/rudegoat/signal-outbound/actions/workflows/ci.yml/badge.svg)](https://github.com/rudegoat/signal-outbound/actions/workflows/ci.yml)

Signal-based outbound qualification: live hiring signals from public job boards → LLM verdicts against a written ICP → **measured** with a hand-labeled eval harness → guardrailed openers. No email is ever sent by this repo.

> 🌐 **Live demo:** [signal-outbound.vercel.app](https://signal-outbound.vercel.app) · 🎥 **Demo video:** _Loom coming soon_

## The idea

Scenario: we sell a (fictional) sales-engagement platform. The strongest buying signal is public: **companies hiring SDR/BDR teams are about to buy sales tooling.** Greenhouse and Lever expose every customer's job board as free JSON — no scraping, no vendor.

```mermaid
flowchart LR
    A[Greenhouse/Lever\npublic APIs] --> B[Collector\nsales-role aggregation]
    B --> C[LLM qualifier\nvs config/icp.md]
    C --> D{Eval harness\nhand-labeled ground truth}
    D -->|precision / recall\nper prompt version| C
    C -->|qualify| E[Guardrailed opener\nregenerate on violation]
    C -->|reject| F[Logged with reasoning]
    E --> G[qualified.csv + openers.csv]
```

## What makes this not a toy

- **The eval harness is the point.** `eval/eval_set.json` holds human labels; `python -m eval.eval` scores the qualifier (accuracy/precision/recall + confusion matrix + per-miss reasoning) and appends to a scoreboard tied to `PROMPT_VERSION`. Prompt changes are measured, not vibed.
- **The qualifier discriminates.** Against the current ICP it *rejects* giants like Datadog (153 open sales roles — enterprise procurement motion, wrong fit per the ICP's own rules) and qualifies focused GTM pushes. Judgment, not keyword matching.
- **Openers have hard guardrails:** ≤40 words, must concretely reference the hiring signal, banned-phrase list (`config/banned.txt`), no exclamation marks. Violations regenerate with the violation named; persistent failures are flagged for human review, never silently shipped.
- **ICP is config, not code.** Swap `config/icp.md` and `config/companies.yaml` for your product and market; nothing else changes.
- **Live data, honest failure modes.** Dead board slugs are reported, not fatal; schema-violating LLM output retries with the validation error fed back.

## Observed metrics

| Metric | Value |
|---|---|
| Companies on the watchlist | 43, all verified against live public boards |
| ATS sources | Greenhouse, Lever, Ashby (Ashby ~doubled mid-market coverage) |
| Score dispersion | 29 distinct scores across 43 companies, range 0–82 |
| Before the rubric | 12 companies shared the identical score of 15 |
| Qualified by the current ICP | 6 of 43 |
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
python -m eval.eval                   # score the qualifier against your labels
python -m app.main                    # web demo (gated)
```

### Labelling the eval set

```bash
python -m eval.label      # walk the companies one at a time, one keypress each
python -m eval.eval       # score the qualifier against your labels
```

`eval.label` shows each company's real hiring signals and takes `q` (qualify),
`r` (reject) or `s` (skip), saving after every answer so it can be resumed.
The labels are a human's judgement of the ICP — the model is then scored
against them, per prompt version, in `eval/history.md`.

## License

MIT
