from app.openers import check_guardrails
from eval.eval import score

SIGNALS = {"company": "Acme", "sales_roles": 6, "sdr_bdr_roles": 3}


def test_clean_opener_passes():
    opener = ("Noticed Acme has 6 open sales roles including 3 SDR seats — "
              "that's usually when sequencing tooling gets decided for the new team.")
    assert check_guardrails(opener, SIGNALS) == []


def test_banned_phrase_caught():
    opener = "I hope this finds you well — saw your 3 SDR openings."
    assert any("banned phrase" in v for v in check_guardrails(opener, SIGNALS))


def test_word_limit_enforced():
    opener = "sales " + "word " * 45
    assert any("words" in v for v in check_guardrails(opener, SIGNALS))


def test_must_reference_signal():
    opener = "Your company is impressive and growing quickly these days."
    assert any("signal" in v for v in check_guardrails(opener, SIGNALS))


def test_eval_score_math():
    labels = {"a": "qualify", "b": "qualify", "c": "reject", "d": "reject"}
    predictions = {"a": "qualify", "b": "reject", "c": "reject", "d": "qualify"}
    s = score(predictions, labels)
    assert s["n"] == 4
    assert s["accuracy"] == 0.5
    assert s["precision"] == 0.5   # 1 tp / (1 tp + 1 fp)
    assert s["recall"] == 0.5      # 1 tp / (1 tp + 1 fn)
    assert s["confusion"] == {"tp": 1, "fp": 1, "fn": 1, "tn": 1}


def test_qualifier_retry_with_fake_model(monkeypatch):
    from app import config
    from app.qualifier import qualify
    monkeypatch.setattr(config, "MOCK", False)

    class Flaky:
        def __init__(self):
            self.calls = 0

        def complete(self, prompt):
            self.calls += 1
            if self.calls == 1:
                return '{"verdict": "maybe", "score": 200}'
            return ('{"size_fit": 20, "industry_fit": 18, "motion_fit": 25, "timing": 15, '
                    '"score": 78, "verdict": "qualify", "reasoning": "fits", '
                    '"key_signals": ["3 SDRs"], "risks": [], "suggested_angle": "new team"}')

    model = Flaky()
    v = qualify({"slug": "acme", **SIGNALS}, model=model)
    assert v.verdict == "qualify" and model.calls == 2


def test_rubric_dimensions_must_sum_to_score(monkeypatch):
    """A model that reports a total unrelated to its own dimensions is retried."""
    from app import config
    from app.qualifier import qualify
    monkeypatch.setattr(config, "MOCK", False)

    class Inconsistent:
        def __init__(self):
            self.calls = 0

        def complete(self, prompt):
            self.calls += 1
            if self.calls == 1:  # dimensions sum to 40, claims 90
                return ('{"size_fit": 10, "industry_fit": 10, "motion_fit": 10, "timing": 10, '
                        '"score": 90, "verdict": "qualify", "reasoning": "x", '
                        '"key_signals": [], "risks": [], "suggested_angle": "y"}')
            return ('{"size_fit": 10, "industry_fit": 10, "motion_fit": 10, "timing": 10, '
                    '"score": 40, "verdict": "reject", "reasoning": "x", '
                    '"key_signals": [], "risks": [], "suggested_angle": ""}')

    model = Inconsistent()
    v = qualify({"slug": "acme", **SIGNALS}, model=model)
    assert model.calls == 2 and v.score == 40


def test_scores_disperse_across_the_watchlist():
    """Guards the failure that motivated the rubric: a dozen identical scores."""
    import json
    from app import config
    verdicts = json.loads((config.FIXTURES_DIR / "verdicts.json").read_text(encoding="utf-8"))
    scores = [v["score"] for v in verdicts.values()]
    assert len(set(scores)) >= len(scores) * 0.5   # at least half the scores distinct
    assert max(scores) - min(scores) >= 40         # and a real spread


def test_mock_verdicts_load():
    from app import config
    from app.qualifier import qualify
    import json
    slug = next(iter(json.loads(
        (config.FIXTURES_DIR / "verdicts.json").read_text(encoding="utf-8"))))
    v = qualify({"slug": slug})
    assert v.verdict in ("qualify", "reject")
