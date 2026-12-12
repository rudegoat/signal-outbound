"""Opener generation with hard guardrails.

An opener that fails a guardrail is regenerated with the violation named;
after 2 retries it's flagged for human review, never silently shipped.
Nothing in this repo sends email.
"""
import logging
import re

from app import config
from app.qualifier import RealModel, plain_punctuation

log = logging.getLogger(__name__)

MAX_WORDS = 40

PROMPT = """Write a cold-email opening line (not a full email) to {company}.

Context: we sell Vantage, a sales-engagement platform. Their hiring signals:
{signals}
Suggested angle: {angle}

Hard rules:
- 40 words maximum, one or two sentences.
- MUST reference their actual hiring signal concretely (roles/numbers).
- No flattery cliches, no exclamation marks, no questions as openers.
- Plain text only, plain hyphens only (never em or en dashes).
- Confident, peer-to-peer tone.
{feedback}"""


def load_banned() -> list[str]:
    path = config.CONFIG_DIR / "banned.txt"
    return [l.strip().lower() for l in path.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]


def check_guardrails(opener: str, signals: dict) -> list[str]:
    violations = []
    if len(opener.split()) > MAX_WORDS:
        violations.append(f"over {MAX_WORDS} words")
    lowered = opener.lower()
    for phrase in load_banned():
        if phrase in lowered:
            violations.append(f'banned phrase: "{phrase}"')
    # must cite the signal: a sales-role keyword or a number from the data
    role_cited = re.search(r"\b(sdr|bdr|sales|account executive|ae|revenue|gtm)\b",
                           lowered)
    numbers = {str(signals.get("sales_roles", "")), str(signals.get("sdr_bdr_roles", ""))}
    number_cited = any(n and n in opener for n in numbers)
    if not (role_cited or number_cited):
        violations.append("does not reference the hiring signal")
    if "!" in opener:
        violations.append("exclamation mark")
    return violations


def generate_opener(signals: dict, angle: str, model=None, *, api_key: str | None = None) -> dict:
    if config.MOCK:
        opener = (f"Saw {signals['company']} has {signals['sales_roles']} open sales roles "
                  f"including SDRs - usually the moment sequencing and coaching tooling "
                  f"gets decided for the new team.")
        return {"opener": opener, "violations": [], "flagged": False, "source": "template"}

    model = model or RealModel(api_key=api_key)
    feedback = ""
    for attempt in range(3):
        opener = model.complete(PROMPT.format(
            company=signals["company"], signals=signals, angle=angle,
            feedback=feedback)).strip().strip('"')
        opener = plain_punctuation(opener)
        violations = check_guardrails(opener, signals)
        if not violations:
            return {"opener": opener, "violations": [], "flagged": False}
        feedback = f"\nYour previous attempt violated: {', '.join(violations)}. Fix and rewrite."
        log.warning("opener attempt %d for %s violated: %s",
                    attempt + 1, signals["company"], violations)
    return {"opener": opener, "violations": violations, "flagged": True}
