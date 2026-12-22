import json

import pytest

from mevduat import commentary, evaluate, pricing


def test_reason_agrees_with_income(market):
    """Money gained at a cost above overnight loses income; money given up at such a cost gains it."""
    for s in evaluate.SCENARIOS:
        r = pricing.scenario(market, *s)
        why = commentary.reason(commentary.facts(*s, r))
        if r["marginal_cost"] is not None:
            assert (r["nii_change"] > 0) == (("ek paranın" in why) == ("ucuz" in why))


def test_damaged_changes_one_digit_at_a_time():
    assert evaluate.damaged("Faiz %4,9 oldu") == ["Faiz %5,9 oldu", "Faiz %4,0 oldu"]


def test_gate_accepts_every_correct_template_and_catches_most_damage(market):
    cases = evaluate.all_facts(market)
    assert all(commentary.write(k, lambda p: "")["audit"]["ok"] for k in cases)
    caught, total, _ = evaluate.gate_strength(cases)
    # The fixture's round rates (43, 44, 38) make chance matches more likely than real data does.
    assert caught / total > 0.9


def test_model_scores(market):
    cases = evaluate.all_facts(market)[:2]
    good = [json.dumps({"yon": commentary.direction(k["Yıllık net faiz geliri değişimi"][0]), "yorum": "Esneklik varsayımdır."}) for k in cases]
    answers = iter([good[0], '{"yon":"artar","yorum":"%99,99"}', good[1]])
    r = evaluate.run_model("deneme", cases, lambda p: next(answers), workers=1)
    assert (r["first"], r["retried"], r["failed"]) == (1, 1, 0)


def test_unreachable_model_is_not_scored(market):
    def ask(prompt):
        raise RuntimeError("giriş yok")
    with pytest.raises(SystemExit):
        evaluate.run_model("deneme", evaluate.all_facts(market), ask)
