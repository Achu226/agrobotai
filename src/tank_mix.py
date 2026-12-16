"""
Tank-mix checker: can these 2-5 sprays go into one tank, and in which order?

Only well-established rules, kept conservative (a wrong "safe" costs a crop; a wrong "careful" costs one jar test):
- Alkaline products (Bordeaux mixture, lime sulphur, lime) break most pesticides down: never mix them with others.
- Sulphur and oils (neem oil, mineral / spray oil) together scorch leaves.
- Living bio-products die in the tank: fungal ones (Trichoderma, Beauveria, Metarhizium, Lecanicillium/Verticillium) with
  any fungicide; bacterial ones (Bt, Pseudomonas, Bacillus subtilis) with copper or antibiotics (streptocycline).
- The same active ingredient twice is a double dose. More than 3 products raises the risk of clumping and leaf burn.
- Banned-in-India ingredients (photo_reader.BANNED_IN_INDIA) are flagged.
Everything else is "no known clash": still do a jar test and follow each label (a label that says "do not mix" wins).
Mixing order follows the formulation (the usual WALES order): water-soluble bags and fertilisers, then dry powders and
granules (WP, WG/WDG, DF, SP, SG), then liquid suspensions (SC, CS, OD), then oils (EC, EW, ME), then solutions (SL),
then surfactants / stickers last.
"""
from __future__ import annotations

import re

from src.photo_reader import banned

MAX_PRODUCTS = 5

_ALKALINE = ("bordeaux", "lime sulphur", "lime sulfur", "lime", "chuna")
_SULPHUR = ("sulphur", "sulfur", "thiovit", "gandhak")
_OIL = ("neem oil", "neem", "azadirachtin", "mineral oil", "spray oil", "horticultural oil", "petroleum oil", "pongamia")
_FUNGAL_BIO = ("trichoderma", "beauveria", "metarhizium", "lecanicillium", "verticillium", "paecilomyces")
_BACTERIAL_BIO = ("bacillus thuringiensis", "bt ", "dipel", "pseudomonas", "bacillus subtilis")
_COPPER_OR_ANTIBIOTIC = ("copper", "bordeaux", "streptocycline", "streptomycin", "kasugamycin", "validamycin")
_FUNGICIDE = (
    "mancozeb", "carbendazim", "copper", "bordeaux", "sulphur", "sulfur", "propiconazole", "hexaconazole", "tebuconazole",
    "difenoconazole", "azoxystrobin", "metalaxyl", "chlorothalonil", "thiophanate", "captan", "zineb", "ziram",
    "tricyclazole", "kresoxim", "trifloxystrobin", "cymoxanil", "dimethomorph", "fungicide", "propineb", "iprodione",
)
_FERTILISER = ("urea", "19:19:19", "13:0:45", "potassium nitrate", "mono ammonium", "map ", "npk", "micronutrient",
               "zinc sulphate", "boron", "borax", "calcium nitrate", "fertiliser", "fertilizer")
_SURFACTANT = ("sticker", "spreader", "surfactant", "wetting agent", "silicone", "teepol", "adjuvant")
# formulation code -> mixing step (lower first)
_STEP = {"WSB": 1, "WP": 2, "WG": 2, "WDG": 2, "DF": 2, "SP": 2, "SG": 2, "SC": 3, "CS": 3, "OD": 3, "FS": 3,
         "EC": 4, "EW": 4, "ME": 4, "SE": 4, "SL": 5}
_STEP_NAMES = {1: "water-soluble fertiliser / bags", 2: "dry powder or granules", 3: "liquid suspension",
               4: "oil-based liquid", 5: "solution", 6: "sticker / surfactant", 9: "unknown form"}
# Active ingredient = the words before the strength ("Mancozeb 75% WP" -> "mancozeb")
_STRENGTH = re.compile(r"\d+(\.\d+)?\s*%.*$")


def _has(name: str, words: tuple[str, ...]) -> bool:
    return any(re.search(rf"(?<![a-z]){re.escape(w.strip())}(?![a-z])", name) for w in words)


def _describe(product: str) -> dict:
    name = " ".join(product.casefold().split())
    # the form may follow the strength without a space: "80WDG", "75%WP"
    code = next((c for c in re.findall(r"(?:\b|(?<=[\d%]))([a-z]{2,3})\b", name) if c.upper() in _STEP), None)
    if _has(name, _SURFACTANT):
        step = 6
    elif _has(name, _FERTILISER):
        step = 1
    else:
        step = _STEP.get(code.upper(), 9) if code else (4 if _has(name, _OIL) else 9)
    return {
        "product": product.strip(),
        "active": _STRENGTH.sub("", name).strip(" -,") or name,
        "step": step,
        "form": _STEP_NAMES[step],
        "alkaline": _has(name, _ALKALINE),
        "sulphur": _has(name, _SULPHUR),
        "oil": _has(name, _OIL),
        "fungal_bio": _has(name, _FUNGAL_BIO),
        "bacterial_bio": _has(name, _BACTERIAL_BIO) or name.startswith("bt"),
        "copper_or_antibiotic": _has(name, _COPPER_OR_ANTIBIOTIC),
        "fungicide": _has(name, _FUNGICIDE),
    }


def check(products: list[str]) -> dict:
    """verdict: do_not_mix (a known clash), careful (allowed but risky), or no_known_clash. Each problem has an
    English `code` (the app words it) and the products involved. `order` = the products in mixing order."""
    items = [_describe(p) for p in products if p and p.strip()]
    if not 2 <= len(items) <= MAX_PRODUCTS:
        raise ValueError(f"Give between 2 and {MAX_PRODUCTS} products.")
    problems: list[dict] = []

    def add(code, severity, *group):
        problems.append({"code": code, "severity": severity, "products": [g["product"] for g in group]})

    for a in items:
        if a["alkaline"]:
            add("alkaline", "do_not_mix", a, *[b for b in items if b is not a])
    sulphur, oil = [i for i in items if i["sulphur"]], [i for i in items if i["oil"]]
    if sulphur and oil:
        add("sulphur_oil", "do_not_mix", *sulphur, *oil)
    for bio in (i for i in items if i["fungal_bio"]):
        killers = [i for i in items if i is not bio and i["fungicide"]]
        if killers:
            add("fungal_bio_fungicide", "do_not_mix", bio, *killers)
    for bio in (i for i in items if i["bacterial_bio"]):
        killers = [i for i in items if i is not bio and i["copper_or_antibiotic"]]
        if killers:
            add("bacterial_bio_copper", "do_not_mix", bio, *killers)
    seen: dict[str, dict] = {}
    for i in items:
        if i["active"] in seen:
            add("same_ingredient", "do_not_mix", seen[i["active"]], i)
        seen.setdefault(i["active"], i)
    bad = banned([{"name": i["product"]} for i in items])
    if bad:
        problems.append({"code": "banned", "severity": "do_not_mix", "products": bad})
    if len(items) > 3:
        add("too_many", "careful", *items)
    unknown = [i for i in items if i["step"] == 9]
    if unknown:
        add("unknown_form", "careful", *unknown)
    verdict = ("do_not_mix" if any(p["severity"] == "do_not_mix" for p in problems)
               else "careful" if problems else "no_known_clash")
    order = sorted(items, key=lambda i: i["step"])
    return {"verdict": verdict, "problems": problems,
            "order": [{"product": i["product"], "form": i["form"]} for i in order]}


if __name__ == "__main__":  # self-check: python -m src.tank_mix
    assert check(["Mancozeb 75% WP", "Imidacloprid 17.8% SL"])["verdict"] == "no_known_clash"
    assert [o["product"] for o in check(["Imidacloprid 17.8% SL", "Mancozeb 75% WP"])["order"]] == [
        "Mancozeb 75% WP", "Imidacloprid 17.8% SL"]
    assert check(["Bordeaux mixture 1%", "Chlorpyriphos 20% EC"])["problems"][0]["code"] == "alkaline"
    assert check(["Sulphur 80% WDG", "Neem oil 1500 ppm"])["verdict"] == "do_not_mix"
    assert check(["Trichoderma viride 1% WP", "Carbendazim 50% WP"])["problems"][0]["code"] == "fungal_bio_fungicide"
    assert check(["Bt (Dipel)", "Copper oxychloride 50% WP"])["problems"][0]["code"] == "bacterial_bio_copper"
    assert check(["Mancozeb 75% WP", "Mancozeb 75% WP"])["problems"][0]["code"] == "same_ingredient"
    assert check(["Phorate 10% CG", "Mancozeb 75% WP"])["problems"][0]["code"] == "banned"
    assert "lime" not in str(check(["Sublime fertiliser", "Mancozeb 75% WP"])["problems"])  # no partial-word match
    print("tank_mix self-check OK")
