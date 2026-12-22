"""AI commentary with a gate: text that contains an unknown number or a wrong direction is not shown.

The model never calculates. It receives finished figures and writes a short comment about them.
"""
import json
import re
import shutil
import subprocess
import tempfile
from typing import Callable

from .pricing import LABELS

NUMBER = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?")
# Digits in maturity names are not figures. Only these exact phrases are ignored.
TERMS = sorted([*LABELS.values(), "1 yıllık", "12 aylık", "12 ay", "30 günlük", "30 gün", "1 puan için"], key=len, reverse=True)
DIRECTIONS = ("artar", "azalir", "degismez")


def tr(value: float, digits: int = 2) -> str:
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def facts(bucket: str, change: float, elasticity: float, s: dict) -> dict[str, tuple[float, str]]:
    """Everything the comment may mention: name -> (value, unit)."""
    out = {
        "Faiz değişikliği": (change, "puan"),
        "Eski mevduat faizi": (s["old_rate"], "%"),
        "Yeni mevduat faizi": (s["new_rate"], "%"),
        "Yeni faizin yıllık bileşiği": (s["new_effective"], "%"),
        "Gecelik faiz (TLREF)": (s["overnight"], "%"),
        "Gecelik faizin yıllık bileşiği": (s["overnight_effective"], "%"),
        "Varsayılan hacim esnekliği (1 puan için)": (elasticity, "%"),
        "Eski hacim": (s["old_volume"], "milyar TL"),
        "Yeni hacim": (s["new_volume"], "milyar TL"),
        "Yıllık net faiz geliri değişimi": (s["nii_change"], "milyar TL"),
        "Net faiz marjı değişimi": (s["nim_change"], "puan"),
        # The loan/deposit ratio is left out: it always moves against liquidity, and the model kept
        # putting both under one verb ("78,00'den 79,94'e, likidite 50,93'e düşüyor").
        "Eski 30 günlük likidite karşılama oranı": (s["liquidity_before"], "%"),
        "Yeni 30 günlük likidite karşılama oranı": (s["liquidity_after"], "%"),
    }
    if s["marginal_cost"] is not None:
        out["Hacim değişiminin marjinal maliyeti (yıllık bileşik)"] = (s["marginal_cost"], "%")
    return out


def direction(nii_change: float) -> str:
    return "degismez" if abs(nii_change) < 0.005 else "artar" if nii_change > 0 else "azalir"


def audit(text: str, claimed: str, known: dict[str, tuple[float, str]]) -> dict:
    """Match every number in the text to a known figure, at the precision the text uses."""
    clean = text
    for term in TERMS:
        clean = re.sub(re.escape(term), " ", clean, flags=re.IGNORECASE)
    numbers, problems = [], []
    for raw in NUMBER.findall(clean):
        plain = raw.replace(".", "").replace(",", ".") if "," in raw or re.fullmatch(r"\d{1,3}(\.\d{3})+", raw) else raw
        digits = len(plain.split(".")[1]) if "." in plain else 0
        source = next((n for n, (v, _) in known.items() if abs(round(abs(v), digits) - float(plain)) < 1e-9), None)
        numbers.append({"number": raw, "source": source})
        if source is None:
            problems.append(f"{raw} hesaplanan verilerde yok")
    expected = direction(known["Yıllık net faiz geliri değişimi"][0])
    if claimed != expected:
        problems.append(f"yön yanlış: yorum '{claimed}' diyor, hesap '{expected}'")
    return {"ok": not problems, "numbers": numbers, "problems": problems}


def briefing(known: dict[str, tuple[float, str]]) -> str:
    """The figures as the model sees them. Every direction and the reason are worked out here.

    The audit cannot notice a true number with a wrong verb ("fell from 78,00 to 78,35"),
    so the model is told which way each figure moves instead of having to work it out.
    """
    lines = []
    for name, (value, unit) in known.items():
        show = lambda v: f"%{tr(v)}" if unit == "%" else f"{tr(v)} {unit}"
        if name.startswith("Yeni ") and f"Eski {name[5:]}" in known:
            continue                                            # already on the line of its old value
        if name.startswith("Eski "):
            new = known[f"Yeni {name[5:]}"][0]
            word = "değişmiyor" if tr(new) == tr(value) else "yükseliyor" if new > value else "düşüyor"
            lines.append(f"- {name[5:].capitalize()}: {show(value)} -> {show(new)} ({word})")
        else:
            lines.append(f"- {name}: {show(value)}")
    lines.append(f"- Net faiz gelirindeki değişimin nedeni: {reason(known)}")
    return "\n".join(lines)


def reason(known: dict[str, tuple[float, str]]) -> str:
    """Why income moves: the cost of the money gained or given up, against overnight funding."""
    marginal = known.get("Hacim değişiminin marjinal maliyeti (yıllık bileşik)")
    if marginal is None:
        return "hacim değişmiyor, yalnızca ödenen faiz değişiyor"
    grows = known["Yeni hacim"][0] > known["Eski hacim"][0]
    costly = marginal[0] > known["Gecelik faizin yıllık bileşiği"][0]
    money = "gelen ek paranın" if grows else "vazgeçilen paranın"
    return f"{money} marjinal maliyeti gecelik fonlamadan {'pahalı' if costly else 'ucuz'}"


SYSTEM = (
    "Bir bankanın bilanço yönetimi ekibine kısa Türkçe yorum yazıyorsun. Kurallar: "
    "Sadece verilen rakamları kullan, yeni rakam hesaplama, tarih yazma. Rakamları verildiği gibi, %44,04 biçiminde yaz. "
    "Yükseliyor/düşüyor bilgisini ve nedeni aynen koru; neden hacmi değil, net faiz gelirini açıklar. "
    "En fazla 3 kısa cümle ve en fazla 6 rakam: ne değişiyor, neden, karar veren neye dikkat etmeli. "
    "Hacim esnekliğinin bir varsayım olduğunu belirt. "
    'Yalnızca şu JSON ile cevap ver: {"yon": "artar|azalir|degismez", "yorum": "..."} '
    "yon alanı yıllık net faiz gelirinin yönüdür."
)


def claude_cli(prompt: str, model: str = "sonnet") -> str:
    """Claude Code in headless mode: no tools, no project files, no saved session."""
    done = subprocess.run(
        ["claude", "-p", "--model", model, "--tools", "", "--strict-mcp-config", "--setting-sources", "",
         "--no-session-persistence", "--system-prompt", SYSTEM],
        input=prompt, capture_output=True, text=True, timeout=120, cwd=tempfile.gettempdir())
    if done.returncode:
        raise RuntimeError((done.stdout or done.stderr).strip()[:120] or f"çıkış kodu {done.returncode}")
    return done.stdout


def template(known: dict) -> str:
    """Used when no model is available or the model fails the audit twice."""
    v = lambda name: tr(abs(known[name][0]))
    change = known["Yıllık net faiz geliri değişimi"][0]
    word = {"artar": "artıyor", "azalir": "azalıyor", "degismez": "değişmiyor"}[direction(change)]
    amount = "" if direction(change) == "degismez" else f" {v('Yıllık net faiz geliri değişimi')} milyar TL"
    return (f"Mevduat faizi %{v('Eski mevduat faizi')} seviyesinden %{v('Yeni mevduat faizi')} seviyesine gelince "
            f"yıllık net faiz geliri{amount} {word}. Gecelik fonlamanın yıllık bileşiği "
            f"%{v('Gecelik faizin yıllık bileşiği')}. Hacim esnekliği bir varsayımdır.")


def write(known: dict, ask: Callable[[str], str] | None = None, attempts: int = 2) -> dict:
    """Ask the model, audit the answer, retry once with the problems, then fall back to the template."""
    if ask is None and shutil.which("claude"):
        ask = claude_cli
    listing = briefing(known)
    prompt, rejected = f"Rakamlar:\n{listing}", []
    for _ in range(attempts if ask else 0):
        try:
            answer = json.loads(re.search(r"\{.*\}", ask(prompt), re.S).group())
            text, claimed = str(answer["yorum"]), str(answer["yon"])
        except (AttributeError, KeyError, TypeError, ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as e:
            why = str(e) if isinstance(e, RuntimeError) else type(e).__name__
            rejected.append({"text": "", "problems": [f"modelden geçerli cevap alınamadı ({why})"],
                             "unavailable": isinstance(e, (RuntimeError, OSError, subprocess.TimeoutExpired))})
            continue
        result = audit(text, claimed, known)
        if result["ok"]:
            return {"text": text, "source": "model", "direction": claimed, "audit": result, "rejected": rejected}
        rejected.append({"text": text, "problems": result["problems"]})
        prompt = f"Rakamlar:\n{listing}\n\nÖnceki cevabın reddedildi: {'; '.join(result['problems'])}. Düzelt."
    text, claimed = template(known), direction(known["Yıllık net faiz geliri değişimi"][0])
    return {"text": text, "source": "template", "direction": claimed,
            "audit": audit(text, claimed, known), "rejected": rejected}
