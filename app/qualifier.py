"""ICP qualification: Claude judges each company's signals against config/icp.md.

Scoring is rubric-based on purpose. A single holistic 0-100 collapses --
early versions returned the identical score of 15 for a dozen different
companies, which makes ranking and eval meaningless. Forcing four scored
dimensions that must sum to the total produces real dispersion and makes
every verdict auditable: you can see *which* dimension failed.

Prompt is versioned so eval/history.md ties each score to a prompt.
"""
import json
import logging
import re

import httpx
from pydantic import BaseModel, Field, ValidationError, model_validator

from app import config

log = logging.getLogger(__name__)

PROMPT_VERSION = "v4-rubric"

PROMPT = """You qualify companies for outbound based on hiring signals and firmographics.

Our ICP definition:
<icp>
{icp}
</icp>

Company data (public job board today + B2B firmographics; a blank
employee_count means the data vendor had no match -- reason without it,
do not assume a size):
<signals>
{signals}
</signals>

Score FOUR dimensions independently, then sum them for `score`:

- size_fit (0-25): headcount inside the ICP band. Unknown headcount -> infer
  cautiously from total_open_roles and award at most 12.
- industry_fit (0-20): B2B software/tech where our playbooks apply.
- motion_fit (0-30): is an OUTBOUND motion being built? SDR/BDR openings are
  the strongest evidence; a wide AE-only spread across many regions is an
  enterprise land-grab, not a new motion.
- timing (0-25): sales_roles_posted_30d and senior sales hires. Stale reqs
  score low even when counts look good.

Then set verdict: "qualify" only if the total clears 55 AND motion_fit >= 15.
Be discriminating -- scores should differ between companies that fail for
different reasons.

Return ONLY JSON:
{{"size_fit": int, "industry_fit": int, "motion_fit": int, "timing": int,
  "score": int, "verdict": "qualify"|"reject",
  "reasoning": "2-3 sentences naming the deciding dimension",
  "key_signals": ["..."], "risks": ["what would make this judgement wrong"],
  "suggested_angle": "one sentence outreach angle, empty if reject"}}"""


class Verdict(BaseModel):
    size_fit: int = Field(ge=0, le=25)
    industry_fit: int = Field(ge=0, le=20)
    motion_fit: int = Field(ge=0, le=30)
    timing: int = Field(ge=0, le=25)
    score: int = Field(ge=0, le=100)
    verdict: str = Field(pattern="^(qualify|reject)$")
    reasoning: str
    key_signals: list[str] = []
    risks: list[str] = []
    suggested_angle: str = ""

    @model_validator(mode="after")
    def _dimensions_must_sum(self):
        total = self.size_fit + self.industry_fit + self.motion_fit + self.timing
        if abs(total - self.score) > 2:      # the model must show its work
            raise ValueError(
                f"score {self.score} != sum of dimensions {total} "
                "(size_fit+industry_fit+motion_fit+timing)")
        return self


class ModelError(RuntimeError):
    """The provider failed or the prompt was refused. Safe to show a generic message."""


class RealModel:
    def __init__(self, api_key: str | None = None):
        # A request key replaces the owner's env key for this object only.
        self._api_key = api_key if api_key else config.ANTHROPIC_API_KEY

    def __repr__(self) -> str:
        return "RealModel(api_key='set')" if self._api_key else "RealModel(api_key='')"

    def complete(self, prompt: str) -> str:
        if len(prompt) > 24000:
            raise ModelError("prompt too large")
        if not self._api_key:
            log.warning("model request skipped: no api key")
            raise ModelError("model provider unavailable")
        try:
            resp = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": self._api_key,
                         "anthropic-version": "2023-06-01",
                         "content-type": "application/json"},
                json={"model": config.MODEL, "max_tokens": config.MAX_OUTPUT_TOKENS,
                      "messages": [{"role": "user", "content": prompt}]},
                timeout=60)
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            # Log the type only. The exception text can carry request headers.
            log.warning("model request failed: %s", type(exc).__name__)
            raise ModelError("model provider unavailable") from None
        try:
            return resp.json()["content"][0]["text"]
        except (KeyError, IndexError, ValueError, TypeError):
            log.warning("model response was not text")
            raise ModelError("model provider unavailable") from None



def plain_punctuation(text: str) -> str:
    """Normalise typographic punctuation to plain ASCII.

    Em and en dashes are a well-known tell of machine-written text, and smart
    quotes render badly in CRM fields and CSV exports.
    """
    for fancy, plain in [("—", " - "), ("–", "-"), ("−", "-"),
                         ("‘", "'"), ("’", "'"),
                         ("“", '"'), ("”", '"'), ("…", "...")]:
        text = text.replace(fancy, plain)
    return re.sub(r"  +", " ", text)


def _parse(raw: str) -> Verdict:
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    return Verdict.model_validate(json.loads(plain_punctuation(text)))


def qualify(company_signals: dict, model=None, *, api_key: str | None = None) -> Verdict:
    if config.MOCK:
        canned = json.loads((config.FIXTURES_DIR / "verdicts.json").read_text(encoding="utf-8"))
        return Verdict.model_validate(canned[company_signals["slug"]])

    model = model or RealModel(api_key=api_key)
    icp = (config.CONFIG_DIR / "icp.md").read_text(encoding="utf-8")
    prompt = PROMPT.format(icp=icp, signals=json.dumps(company_signals, indent=1))
    last_error = ""
    for _ in range(3):
        raw = model.complete(prompt if not last_error else
                             prompt + f"\n\nPrevious output was invalid: {last_error}\n"
                                      "Return corrected JSON only.")
        try:
            return _parse(raw)
        except (json.JSONDecodeError, ValidationError) as exc:
            last_error = str(exc)[:400]
            log.warning("qualifier output invalid: %s", last_error[:120])
    raise ModelError(f"qualifier failed validation 3x for {company_signals.get('slug')}")
