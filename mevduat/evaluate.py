"""Measures two things and writes docs/model-karsilastirma.md:

1. The gate itself: correct texts are damaged one number at a time. How many does the audit catch?
2. The models: each one comments on the same scenarios. How many comments pass on the first try?

Run: python -m mevduat.evaluate --models sonnet haiku     (needs a logged-in Claude Code)
     python -m mevduat.evaluate --models                  (gate only, no model calls)
"""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from functools import partial

from . import commentary, db, pricing
from .config import ROOT

# (bucket, rate change, elasticity): both directions, all maturities, small and large effects
SCENARIOS = [("1A", 1.0, 2.0), ("1A", -2.0, 5.0), ("3A", 1.0, 2.0), ("3A", -1.0, 10.0), ("3A", 0.25, 0.0),
             ("3A", 3.0, 30.0), ("6A", 0.5, 15.0), ("6A", -1.5, 3.0), ("1Y+", 2.0, 25.0), ("1Y+", -3.0, 20.0)]
REPORT = ROOT / "docs" / "model-karsilastirma.md"


def all_facts(m: pricing.Market) -> list[dict]:
    return [commentary.facts(*s, pricing.scenario(m, *s)) for s in SCENARIOS]


def damaged(text: str) -> list[str]:
    """Copies of the text in which one digit of one figure is raised by one (9 becomes 0)."""
    out = []
    for match in commentary.NUMBER.finditer(text):
        for i in range(match.start(), match.end()):
            if text[i].isdigit():
                out.append(text[:i] + str((int(text[i]) + 1) % 10) + text[i + 1:])
    return out


def gate_strength(cases: list[dict]) -> tuple[int, int, list[str]]:
    """(caught, total, missed texts) over every damaged copy of the correct template texts."""
    total, missed = 0, []
    for known in cases:
        way = commentary.direction(known["Yıllık net faiz geliri değişimi"][0])
        for text in damaged(commentary.template(known)):
            total += 1
            if commentary.audit(text, way, known)["ok"]:
                missed.append(text)
    return total - len(missed), total, missed


def run_model(model: str, cases: list[dict], ask=None, workers: int = 5) -> dict:
    ask = ask or partial(commentary.claude_cli, model=model)
    first = retried = failed = 0
    problems, samples, seconds = [], [], 0.0

    def timed(known: dict) -> tuple[dict, float]:
        start = time.perf_counter()
        return commentary.write(known, ask), time.perf_counter() - start

    with ThreadPoolExecutor(workers) as pool:
        results = pool.map(timed, cases)                        # keeps the order of the scenarios
    for out, took in results:
        seconds += took
        # An answer we never received says nothing about the model, so the run stops instead of scoring 0.
        silent = [r for r in out["rejected"] if r.get("unavailable")]
        if silent:
            raise SystemExit(f"{model} cevap vermedi, rapor yazılmadı: {silent[0]['problems'][0]}")
        first += out["source"] == "model" and not out["rejected"]
        retried += out["source"] == "model" and bool(out["rejected"])
        failed += out["source"] == "template"
        problems += [p for r in out["rejected"] for p in r["problems"]]
        samples.append(out["text"])
    print(f"  {model}: ilk denemede {first}/{len(cases)}, düzeltince {retried}")
    return {"model": model, "first": first, "retried": retried, "failed": failed, "problems": problems,
            "seconds": seconds / len(cases), "samples": samples}


def report(gate: tuple[int, int, list[str]], models: list[dict], n: int, today: date) -> str:
    caught, total, missed = gate
    pct = lambda a, b: commentary.tr(a / b * 100, 0)
    out = ["# Denetim ve model karşılaştırması", "",
           f"Ölçüm tarihi: {today:%d.%m.%Y}. Komut: `python -m mevduat.evaluate`. {n} sabit senaryo kullanıldı.", "",
           "## Denetim bozuk sayıyı yakalıyor mu?", "",
           "Doğru metinlerdeki sayıların her basamağı tek tek değiştirildi ve metin yeniden denetlendi.", "",
           f"**{total} bozuk metinden {caught} tanesi yakalandı (%{pct(caught, total)}).**", ""]
    if missed:
        out += ["Kaçanlar, bozulan sayının rastlantıyla başka bir gerçek veriye eşit olduğu metinlerdir. Örnek:", "",
                f"> {missed[0]}", ""]
    if models:
        out += ["## Modeller", "", "| Model | İlk denemede geçti | Düzeltince geçti | Geçemedi | Yorum başına süre |",
                "|---|---|---|---|---|"]
        out += [f"| {r['model']} | {r['first']}/{n} | {r['retried']}/{n} | {r['failed']}/{n} | "
                f"{commentary.tr(r['seconds'], 1)} sn |" for r in models]
        out += ["", f"{n} senaryo küçük bir örnektir; aradaki 1-2 yorumluk fark modelin daha iyi olduğunu kanıtlamaz.", ""]
        for r in models:
            if r["problems"]:
                out += [f"**{r['model']} için ret sebepleri:**", "", *[f"- {p}" for p in r["problems"]], ""]
            out += [f"**{r['model']}, 3. senaryo:**", "", f"> {r['samples'][2]}", ""]
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="*", default=["sonnet", "haiku"])
    names = parser.parse_args().models
    con = db.connect()
    m = pricing.market_from_rows(db.query(con, "latest"), pricing.bank_from_rows(db.query(con, "balance")))
    cases = all_facts(m)
    gate = gate_strength(cases)
    print(f"Denetim: {gate[0]}/{gate[1]} bozuk metin yakalandı")
    models = [run_model(name, cases) for name in names]
    REPORT.write_text(report(gate, models, len(cases), date.today()), encoding="utf-8")
    if models:
        raw = REPORT.with_suffix(".json")
        raw.write_text(json.dumps(models, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Rapor:", REPORT)


if __name__ == "__main__":
    main()
