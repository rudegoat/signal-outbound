"""ICP qualification: Claude judges each company's hiring signals against
config/icp.md. Structured verdicts, validated; prompt is versioned so eval
history tracks which prompt produced which score."""
import json
import logging

import httpx
from pydantic import BaseModel, Field, ValidationError

from app import config

log = logging.getLogger(__name__)

PROMPT_VERSION = "v3"

PROMPT = """You qualify companies for outbound based on hiring signals.

Our ICP definition:
<icp>
{icp}
</icp>

Company hiring signals (from their public job board today):
<signals>
{signals}
</signals>

Judge STRICTLY against the ICP. Pay attention to the rejection rules and the
sales-to-total hiring ratio nuance. Return ONLY JSON:
{{"verdict": "qualify" | "reject", "score": 0-100, "reasoning": "2-3 sentences",
 "key_signals": ["..."], "suggested_angle": "one sentence on the outreach angle, empty if reject"}}"""


class Verdict(BaseModel):
    verdict: str = Field(pattern="^(qualify|reject)$")
    score: int = Field(ge=0, le=100)
    reasoning: str
    key_signals: list[str] = []
    suggested_angle: str = ""


class RealModel:
    def complete(self, prompt: str) -> str:
        resp = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": config.ANTHROPIC_API_KEY,
                     "anthropic-version": "2023-06-01",
                     "content-type": "application/json"},
            json={"model": config.MODEL, "max_tokens": 500,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=60)
        resp.raise_for_status()
        return resp.json()["content"][0]["text"]


def _parse(raw: str) -> Verdict:
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    return Verdict.model_validate(json.loads(text))


def qualify(company_signals: dict, model=None) -> Verdict:
    if config.MOCK:
        canned = json.loads((config.FIXTURES_DIR / "verdicts.json").read_text(encoding="utf-8"))
        return Verdict.model_validate(canned[company_signals["slug"]])

    model = model or RealModel()
    icp = (config.CONFIG_DIR / "icp.md").read_text(encoding="utf-8")
    prompt = PROMPT.format(icp=icp, signals=json.dumps(company_signals, indent=1))
    last_error = ""
    for attempt in range(3):
        raw = model.complete(prompt if not last_error else
                             prompt + f"\n\nPrevious output was invalid: {last_error}\nReturn corrected JSON only.")
        try:
            return _parse(raw)
        except (json.JSONDecodeError, ValidationError) as exc:
            last_error = str(exc)[:400]
    raise RuntimeError(f"qualifier failed validation 3x for {company_signals['slug']}")
