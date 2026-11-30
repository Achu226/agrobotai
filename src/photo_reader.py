"""Reads photos and speech with the local AI (gemma3:4b in Ollama), always as a draft the farmer checks:

  read_bill(image)       shop bill -> diary entries (item, quantity, amount, kind)
  read_pesticide(image)  pesticide label -> product, active ingredients, waiting period, banned-in-India warning,
                         and whether it fits the farmer's last scan
  diary_from_text(text)  "spent 500 rupees on urea today" -> one diary entry

Each photo is first described with a neutral question (src/soil_card.py: asking "is this a soil card?" made the model
invent one), so a leaf or a selfie is refused before any number is read.
"""

from __future__ import annotations

import base64
import io
import re
from datetime import date, timedelta

from src import config
from src.soil_card import CHECK_PROMPT, _ask

# Pesticides banned for manufacture, import and use in India (Central Insecticides Board & Registration Committee lists
# and the Gazette orders of 2018 and 2020). Lower-case active-ingredient names; check the current CIB&RC list for changes.
BANNED_IN_INDIA = {
    "aldrin",
    "benzene hexachloride",
    "bhc",
    "calcium cyanide",
    "chlordane",
    "copper acetoarsenite",
    "dibromochloropropane",
    "endrin",
    "ethyl mercury chloride",
    "ethyl parathion",
    "parathion",
    "heptachlor",
    "menazone",
    "nitrofen",
    "paraquat dimethyl sulphate",
    "pentachloronitrobenzene",
    "pentachlorophenol",
    "phenyl mercury acetate",
    "sodium methane arsonate",
    "tetradifon",
    "toxaphene",
    "aldicarb",
    "chlorobenzilate",
    "dieldrin",
    "maleic hydrazide",
    "ethylene dibromide",
    "trichloroacetic acid",
    "metoxuron",
    "chlorfenvinphos",
    "lindane",
    "endosulfan",
    "ddt",
    # Gazette order 2018
    "benomyl",
    "carbaryl",
    "diazinon",
    "fenarimol",
    "fenthion",
    "linuron",
    "methoxy ethyl mercury chloride",
    "methyl parathion",
    "sodium cyanide",
    "thiometon",
    "tridemorph",
    "trifluralin",
    # Gazette order 2020 (in force from 31 December 2020)
    "alachlor",
    "dichlorvos",
    "phorate",
    "phosphamidon",
    "triazophos",
    "trichlorfon",
}
BANNED_NOTE = "Based on the CIB&RC banned list (orders up to 2020). Confirm with your agriculture officer."

BILL_WORDS = ("bill", "invoice", "receipt", "cash memo", "memo", "பில்", "ரசீது")
LABEL_WORDS = (
    "pesticide",
    "insecticide",
    "fungicide",
    "herbicide",
    "weedicide",
    "bactericide",
    "chemical",
    "label",
    "bottle",
    "agrochemical",
    "spray",
)

BILL_PROMPT = (
    "This is a photo of a shop bill. Read ONLY what is printed or written on it. Reply with JSON:\n"
    '{"shop": shop name or null, "date": date as YYYY-MM-DD or null, '
    '"items": [{"name": item name, "quantity": quantity with unit or null, "amount": amount in rupees as a number}], '
    '"total": bill total as a number or null}\n'
    "Use null for anything not readable. Never guess or calculate a value."
)
LABEL_PROMPT = (
    "This is a photo of a pesticide container label. Read ONLY what is printed on it. Reply with JSON:\n"
    '{"product": brand / product name, "active_ingredients": [{"name": chemical name, "percent": percent as printed}], '
    '"type": "insecticide" | "fungicide" | "herbicide" | "bactericide" | "other", '
    '"crops": [crops named on the label], "targets": [pests or diseases named on the label], '
    '"waiting_days": waiting period before harvest in days as a number or null, '
    '"toxicity": colour of the toxicity triangle ("red" | "yellow" | "blue" | "green") or null}\n'
    "Use null or [] for anything not printed. Never guess."
)
DIARY_PROMPT = (
    "A farmer said this about work on the farm. Turn it into one diary entry. Reply with JSON:\n"
    '{"kind": one of "spray", "fertilizer", "irrigation", "sowing", "weeding", "harvest", "labour", "sale", "note", '
    '"product": product, crop or worker name or "", "quantity": quantity with unit or "", '
    '"cost": the rupees in the sentence as a number (money spent, or for "sale" the money received) or null, '
    '"plot": field or plot name or "", "days_ago": 0 for today, 1 for yesterday, or null if no day is said}\n'
    "Today = இன்று = 0. Yesterday = நேற்று = 1. Use only what the farmer said. Never invent a number.\n"
    "Examples:\n"
    '"Sold 200 kg brinjal for 4000 rupees" -> {"kind": "sale", "product": "brinjal", "quantity": "200 kg", "cost": 4000, '
    '"plot": "", "days_ago": null}\n'
    '"இன்று மூன்று வேலையாட்களுக்கு 900 ரூபாய் கூலி" -> {"kind": "labour", "product": "", "quantity": "3 workers", '
    '"cost": 900, "plot": "", "days_ago": 0}'
)
KINDS = (
    "spray",
    "fertilizer",
    "irrigation",
    "sowing",
    "weeding",
    "harvest",
    "labour",
    "sale",
    "note",
)
FERTILIZER_WORDS = (
    "urea",
    "dap",
    "potash",
    "mop",
    "npk",
    "complex",
    "fertili",
    "super phosphate",
    "ammonium",
    "zinc",
    "gypsum",
    "உரம்",
    "யூரியா",
)
SPRAY_WORDS = (
    "cide",
    "mancozeb",
    "copper",
    "neem",
    "spray",
    "sulphur",
    "sulfur",
    "chlor",
    "cyper",
    "imida",
    "mectin",
    "மருந்து",
)
SEED_WORDS = ("seed", "seedling", "விதை", "நாற்று")


def _jpeg_b64(image_rgb) -> str:
    from PIL import Image

    img = Image.fromarray(image_rgb)
    img.thumbnail((1600, 1600))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode()


def _is(seen: dict, words: tuple[str, ...]) -> bool:
    text = f"{seen.get('what') or ''} {seen.get('heading') or ''}".casefold()
    return any(w in text for w in words)


def _num(v, lo: float = 0, hi: float = 10_000_000) -> float | None:
    try:
        x = float(str(v).replace(",", "").replace("₹", "").replace("Rs", "").strip())
    except (TypeError, ValueError):
        return None
    return x if lo <= x <= hi else None


def _iso(v) -> str | None:
    try:
        return date.fromisoformat(str(v)).isoformat()
    except (TypeError, ValueError):
        return None


def kind_of(item: str) -> str:
    n = item.casefold()
    if any(w in n for w in FERTILIZER_WORDS):
        return "fertilizer"
    if any(w in n for w in SPRAY_WORDS):
        return "spray"
    if any(w in n for w in SEED_WORDS):
        return "sowing"
    return "note"


def clean_bill(raw: dict) -> dict:
    items = []
    for it in raw.get("items") if isinstance(raw.get("items"), list) else []:
        if not isinstance(it, dict) or not str(it.get("name") or "").strip():
            continue
        name = str(it["name"]).strip()[:80]
        items.append(
            {
                "name": name,
                "quantity": str(it.get("quantity") or "")[:40] or None,
                "amount": _num(it.get("amount")),
                "kind": kind_of(name),
            }
        )
    return {
        "is_bill": True,
        "shop": str(raw.get("shop") or "")[:80] or None,
        "date": _iso(raw.get("date")),
        "items": items,
        "total": _num(raw.get("total")),
    }


def read_bill(image_rgb) -> dict:
    jpeg, model = _jpeg_b64(image_rgb), config.ADVISOR_MODEL or "gemma3:4b"
    seen = _ask(CHECK_PROMPT, jpeg, model)
    if not _is(seen, BILL_WORDS):
        return {
            "is_bill": False,
            "items": [],
            "model": model,
            "seen": str(seen.get("what") or "")[:200],
        }
    return clean_bill(_ask(BILL_PROMPT, jpeg, model)) | {"model": model}


def banned(ingredients: list[dict]) -> list[str]:
    out = []
    for ing in ingredients:
        name = re.sub(r"[^a-z ]", " ", str(ing.get("name") or "").casefold())
        name = " ".join(name.split())
        if any(
            b == name or re.search(rf"\b{re.escape(b)}\b", name)
            for b in BANNED_IN_INDIA
        ):
            out.append(ing.get("name"))
    return out


def fit_for_scan(label: dict, scan: dict | None) -> dict | None:
    """Does the label fit the problem the farmer's scan found? Only compares types and the dosage table's products."""
    if not scan:
        return None
    from src.dosage_calculator import DosageCalculator

    res = scan.get("result") or {}
    disease, pest = res.get("disease") or {}, res.get("pest") or {}
    found = (
        disease.get("display_name")
        if disease.get("state") == "disease_detected"
        else (
            pest.get("display_name") if pest.get("state") == "pest_detected" else None
        )
    )
    if not found:
        return {
            "problem": None,
            "verdict": "no_problem",
            "message": "Your last scan found no disease or pest to spray for.",
        }
    is_pest = (
        pest.get("state") == "pest_detected"
        and disease.get("state") != "disease_detected"
    )
    kind = label.get("type")
    if (is_pest and kind == "fungicide") or (not is_pest and kind == "insecticide"):
        return {
            "problem": found,
            "verdict": "wrong_type",
            "message": f"This is a {kind}, but your scan found {found}, which needs a "
            f"{'insecticide' if is_pest else 'fungicide or bactericide'}.",
        }
    names = " ".join(
        str(i.get("name") or "") for i in label.get("active_ingredients") or []
    ).casefold()
    listed = [
        t
        for t in DosageCalculator.TREATMENTS.values()
        for p in (t["chemical"]["name"], t["organic"]["name"])
        if names and p.split()[0].casefold() in names
    ]
    return {
        "problem": found,
        "verdict": "listed" if listed else "check",
        "message": "This active ingredient is in the app's treatment list."
        if listed
        else f"Not in the app's treatment list for {found}: ask your agriculture officer before using it.",
    }


def clean_label(raw: dict) -> dict:
    ings = [
        {
            "name": str(i.get("name"))[:60],
            "percent": str(i.get("percent") or "")[:20] or None,
        }
        for i in (
            raw.get("active_ingredients")
            if isinstance(raw.get("active_ingredients"), list)
            else []
        )
        if isinstance(i, dict) and i.get("name")
    ]
    days = _num(raw.get("waiting_days"), 0, 365)
    return {
        "is_label": True,
        "product": str(raw.get("product") or "")[:80] or None,
        "active_ingredients": ings,
        "type": raw.get("type")
        if raw.get("type") in ("insecticide", "fungicide", "herbicide", "bactericide")
        else "other",
        "crops": [str(c)[:40] for c in raw.get("crops") or [] if c][:12]
        if isinstance(raw.get("crops"), list)
        else [],
        "targets": [str(c)[:60] for c in raw.get("targets") or [] if c][:12]
        if isinstance(raw.get("targets"), list)
        else [],
        "waiting_days": int(days) if days is not None else None,
        "harvest_safe_from": (date.today() + timedelta(days=int(days))).isoformat()
        if days is not None
        else None,
        "toxicity": raw.get("toxicity")
        if raw.get("toxicity") in ("red", "yellow", "blue", "green")
        else None,
    }


def read_pesticide(image_rgb, scan: dict | None = None) -> dict:
    jpeg, model = _jpeg_b64(image_rgb), config.ADVISOR_MODEL or "gemma3:4b"
    seen = _ask(CHECK_PROMPT, jpeg, model)
    if not _is(seen, LABEL_WORDS):
        return {
            "is_label": False,
            "model": model,
            "seen": str(seen.get("what") or "")[:200],
        }
    label = clean_label(_ask(LABEL_PROMPT, jpeg, model))
    return label | {
        "banned": banned(label["active_ingredients"]),
        "banned_note": BANNED_NOTE,
        "fit": fit_for_scan(label, scan),
        "model": model,
    }


def clean_diary(raw: dict, today: date | None = None) -> dict:
    today = today or date.today()
    ago = _num(raw.get("days_ago"), 0, 60)
    kind = raw.get("kind") if raw.get("kind") in KINDS else "note"
    return {
        "kind": kind,
        "product": str(raw.get("product") or "")[:80],
        "quantity": str(raw.get("quantity") or "")[:40],
        "cost": _num(raw.get("cost")),
        "plot": str(raw.get("plot") or "")[:60],
        "done_on": (today - timedelta(days=int(ago or 0))).isoformat(),
    }


def diary_from_text(text: str) -> dict:
    import json

    from src.farm_advisor import _complete

    content, model = _complete(
        [
            {"role": "system", "content": DIARY_PROMPT},
            {"role": "user", "content": text},
        ],
        max_tokens=200,
        json_mode=True,
    )
    try:
        raw = json.loads(content)
    except ValueError:
        raw = {}
    return clean_diary(raw if isinstance(raw, dict) else {}) | {
        "text": text,
        "model": model,
    }


if __name__ == "__main__":
    assert (
        kind_of("Urea 45 kg") == "fertilizer"
        and kind_of("Mancozeb 75% WP") == "spray"
        and kind_of("Tomato seeds") == "sowing"
    )
    b = clean_bill(
        {
            "shop": "Sri Murugan Agro",
            "date": "2026-11-28",
            "items": [
                {"name": "DAP 50 kg", "quantity": "1 bag", "amount": "1,350"},
                {"name": "", "amount": 5},
            ],
            "total": "1350",
        }
    )
    assert (
        b["items"]
        == [
            {
                "name": "DAP 50 kg",
                "quantity": "1 bag",
                "amount": 1350.0,
                "kind": "fertilizer",
            }
        ]
        and b["total"] == 1350
    )
    assert banned([{"name": "Phorate 10% CG"}, {"name": "Mancozeb"}]) == [
        "Phorate 10% CG"
    ]
    assert banned([{"name": "Dichlorvos 76% EC"}]) and not banned(
        [{"name": "Imidacloprid"}]
    )
    lab = clean_label(
        {
            "product": "X",
            "active_ingredients": [{"name": "Mancozeb", "percent": "75%"}],
            "type": "fungicide",
            "waiting_days": "7",
        }
    )
    assert (
        lab["waiting_days"] == 7
        and lab["harvest_safe_from"] == (date.today() + timedelta(days=7)).isoformat()
    )
    scan = {
        "result": {
            "disease": {
                "state": "disease_detected",
                "display_name": "Tomato Early Blight",
            },
            "pest": {"state": "no_pest_detected"},
        }
    }
    assert fit_for_scan(lab, scan)["verdict"] == "listed"
    assert fit_for_scan(lab | {"type": "insecticide"}, scan)["verdict"] == "wrong_type"
    d = clean_diary(
        {"kind": "fertilizer", "product": "urea", "cost": "500", "days_ago": 1},
        date(2026, 11, 30),
    )
    assert d == {
        "kind": "fertilizer",
        "product": "urea",
        "quantity": "",
        "cost": 500.0,
        "plot": "",
        "done_on": "2026-11-29",
    }
    assert clean_diary({"kind": "party"})["kind"] == "note"
    print("ok")
