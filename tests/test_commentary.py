import pytest

from mevduat import commentary, pricing


@pytest.fixture
def known(market):
    return commentary.facts("3A", 1.0, 2.0, pricing.scenario(market, "3A", 1.0, 2.0))


def test_true_text_passes(known):
    result = commentary.audit("3 aya kadar vadede faiz %44,00 iken %45,00 oluyor.", "azalir", known)
    assert result["ok"] and [n["number"] for n in result["numbers"]] == ["44,00", "45,00"]


@pytest.mark.parametrize("text,way", [("Faiz %46,10 oluyor.", "azalir"), ("Faiz %45,00 oluyor.", "artar"),
                                      ("Müşterilerin 7 kadarı gider.", "azalir")])
def test_invented_number_or_wrong_direction_fails(known, text, way):
    assert not commentary.audit(text, way, known)["ok"]


def test_model_gets_one_retry_with_the_reason(known):
    prompts = []
    def ask(prompt):
        prompts.append(prompt)
        return '{"yon":"azalir","yorum":"Faiz %99,90 olur."}' if len(prompts) == 1 else '{"yon":"azalir","yorum":"Faiz %45,00 olur."}'
    out = commentary.write(known, ask)
    assert out["source"] == "model" and len(out["rejected"]) == 1 and "99,90" in prompts[1]


@pytest.mark.parametrize("answer", ["bozuk cevap", '{"yon":"artar","yorum":"Gelir artar."}', "[1]"])
def test_falls_back_to_a_template_that_passes_its_own_audit(known, answer):
    out = commentary.write(known, lambda p: answer)
    assert out["source"] == "template" and out["audit"]["ok"] and len(out["rejected"]) == 2


def test_elasticity_wording_is_not_an_invented_number(market):
    known = commentary.facts("3A", 2.0, 5.0, pricing.scenario(market, "3A", 2.0, 5.0))
    assert commentary.audit("Esneklik (1 puan için %5,00) varsayımdır.", "azalir", known)["ok"]
    assert not commentary.audit("Gelir 1 milyar TL azalır.", "azalir", known)["ok"]


@pytest.mark.parametrize("change,word,why", [
    (1.0, "(yükseliyor)", "gelen ek paranın marjinal maliyeti gecelik fonlamadan pahalı"),
    (-1.0, "(düşüyor)", "vazgeçilen paranın marjinal maliyeti gecelik fonlamadan pahalı")])
def test_briefing_tells_the_model_each_direction(market, change, word, why):
    text = commentary.briefing(commentary.facts("3A", change, 2.0, pricing.scenario(market, "3A", change, 2.0)))
    liquidity = next(line for line in text.splitlines() if line.startswith("- 30 günlük likidite"))
    assert liquidity.endswith(word) and why in text
