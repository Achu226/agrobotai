"""Harvest yield, crop price trend + sell alert, and the spoken daily briefing — all from the farmer's own records.

Yield comes from diary "harvest" entries (quantity like "350 kg", "4 quintal", "1.2 ton"), money from the diary
costs and "sale" entries, plot size from store.plot_areas. Prices: the farmer's own sales, the village average
(only weeks with sales by 2+ farmers, so no single farmer's price is shown) and live mandi prices when a
data.gov.in key is set. Seasons follow the Tamil Nadu calendar: kharif Jun-Oct, rabi Nov-Mar, summer Apr-May.
"""

import re
from collections import Counter, defaultdict
from datetime import date, timedelta

# unit word -> kg; a bare number is kg
UNITS = {
    "kg": 1,
    "kgs": 1,
    "kilo": 1,
    "kilos": 1,
    "kilogram": 1,
    "kilograms": 1,
    "கிலோ": 1,
    "g": 0.001,
    "gm": 0.001,
    "gram": 0.001,
    "grams": 0.001,
    "கிராம்": 0.001,
    "q": 100,
    "qtl": 100,
    "quintal": 100,
    "quintals": 100,
    "குவிண்டால்": 100,
    "t": 1000,
    "ton": 1000,
    "tons": 1000,
    "tonne": 1000,
    "tonnes": 1000,
    "டன்": 1000,
}
_QTY = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*([^\d\s.,]*)\s*$")


def to_kg(quantity: str | None) -> float | None:
    """'350 kg' -> 350.0, '4 quintal' -> 400.0, '12' -> 12.0; None for bags, litres or anything unclear."""
    m = _QTY.match(
        (quantity or "").replace(",", ".", 1)
        if (quantity or "").count(",") == 1
        else (quantity or "")
    )
    if not m:
        return None
    unit = m.group(2).casefold().rstrip(".")
    factor = 1 if unit == "" else UNITS.get(unit)
    return float(m.group(1).replace(",", ".")) * factor if factor else None


def season_of(day: str) -> str:
    y, mth = int(day[:4]), int(day[5:7])
    if 6 <= mth <= 10:
        return f"Kharif {y}"
    if 4 <= mth <= 5:
        return f"Summer {y}"
    start = y if mth >= 11 else y - 1
    return f"Rabi {start}-{str(start + 1)[2:]}"


def yield_summary(diary: list[dict], areas: dict[str, float]) -> list[dict]:
    """One row per plot and season that has a harvest: kg, acres, kg per acre, money and profit per kg."""
    groups: dict[tuple, dict] = defaultdict(
        lambda: {
            "kg": 0.0,
            "unclear": 0,
            "spent": 0.0,
            "earned": 0.0,
            "crops": Counter(),
        }
    )
    for e in diary:
        g = groups[(e["plot"].casefold(), season_of(e["done_on"]))]
        g["plot"] = g.get("plot") or e["plot"]
        if e["kind"] == "harvest":
            kg = to_kg(e.get("quantity"))
            if kg is None:
                g["unclear"] += 1
            else:
                g["kg"] += kg
            g["harvests"] = g.get("harvests", 0) + 1
        if (
            e["kind"] in ("harvest", "sowing", "sale")
            and (e.get("product") or "").strip()
        ):
            g["crops"][e["product"].strip().title()] += 1
        if e.get("cost") is not None:
            g["earned" if e["kind"] == "sale" else "spent"] += e["cost"]
    areas_cf = {k.casefold(): v for k, v in areas.items()}
    rows = []
    for (plot_cf, season), g in groups.items():
        if not g.get("harvests"):
            continue
        acres = areas_cf.get(plot_cf)
        profit = g["earned"] - g["spent"]
        rows.append(
            {
                "plot": g["plot"],
                "season": season,
                "crop": g["crops"].most_common(1)[0][0] if g["crops"] else None,
                "harvest_kg": round(g["kg"], 1),
                "unclear_entries": g["unclear"],
                "acres": acres,
                "kg_per_acre": round(g["kg"] / acres, 1) if acres and g["kg"] else None,
                "spent": round(g["spent"], 2),
                "earned": round(g["earned"], 2),
                "profit": round(profit, 2),
                "profit_per_kg": round(profit / g["kg"], 2) if g["kg"] else None,
            }
        )
    return sorted(rows, key=lambda r: (r["season"][-7:], r["plot"]), reverse=True)


def _per_kg(entries: list[dict]) -> list[dict]:
    out = []
    for e in entries:
        kg = to_kg(e.get("quantity"))
        if kg and e.get("cost"):
            out.append(
                {
                    "date": e["done_on"],
                    "rs_per_kg": round(e["cost"] / kg, 2),
                    "kg": kg,
                    "user_id": e.get("user_id"),
                }
            )
    return out


def village_weekly(sales: list[dict], min_farmers: int = 2) -> list[dict]:
    """Weighted Rs/kg per week (Monday date), only for weeks with sales by at least min_farmers farmers."""
    weeks: dict[str, dict] = defaultdict(
        lambda: {"rs": 0.0, "kg": 0.0, "farmers": set()}
    )
    for s in _per_kg(sales):
        d = date.fromisoformat(s["date"])
        w = weeks[(d - timedelta(days=d.weekday())).isoformat()]
        w["rs"] += s["rs_per_kg"] * s["kg"]
        w["kg"] += s["kg"]
        w["farmers"].add(s["user_id"])
    return [
        {
            "week": k,
            "rs_per_kg": round(v["rs"] / v["kg"], 2),
            "farmers": len(v["farmers"]),
        }
        for k, v in sorted(weeks.items())
        if len(v["farmers"]) >= min_farmers
    ]


def mandi_rs_per_kg(mandi: dict) -> float | None:
    """Median modal price of today's mandi rows (Rs/quintal) as Rs/kg."""
    modal = sorted(
        r["modal_price"]
        for r in (mandi.get("records") or mandi.get("rows") or [])
        if r.get("modal_price")
    )
    return round(modal[len(modal) // 2] / 100, 2) if mandi.get("ok") and modal else None


def latest_price(
    mandi_per_kg: float | None, village: list[dict], today: date
) -> dict | None:
    """Mandi today, else the village average of the last 14 days. The farmer's own sales never count here."""
    if mandi_per_kg is not None:
        return {"source": "mandi", "rs_per_kg": mandi_per_kg, "date": today.isoformat()}
    recent = [
        w for w in village if w["week"] >= (today - timedelta(days=14)).isoformat()
    ]
    return (
        {
            "source": "village",
            "rs_per_kg": recent[-1]["rs_per_kg"],
            "date": recent[-1]["week"],
        }
        if recent
        else None
    )


def price_trend(
    crop: str,
    my_diary: list[dict],
    village_sales: list[dict],
    mandi: dict,
    target: float | None,
    today: date,
) -> dict:
    mine = [
        {k: p[k] for k in ("date", "rs_per_kg")}
        for p in _per_kg(
            [
                e
                for e in my_diary
                if e["kind"] == "sale"
                and (e.get("product") or "").casefold() == crop.casefold()
            ]
        )
    ]
    village = village_weekly(village_sales)
    latest = latest_price(mandi_rs_per_kg(mandi), village, today)
    return {
        "crop": crop,
        "mine": sorted(mine, key=lambda p: p["date"]),
        "village": village,
        "mandi": mandi
        if mandi.get("ok")
        else {"ok": False, "code": mandi.get("code"), "error": mandi.get("error")},
        "latest": latest,
        "target_rs_per_kg": target,
        "sell_now": bool(latest and target and latest["rs_per_kg"] >= target),
    }


# ---------------------------------------------------------------- spoken daily briefing

T = {
    "en": {
        "hello": "Good morning. Here is your farm news for today.",
        "spray_now": "Now is a good time to spray.",
        "spray_window": "Best time to spray today is {start} to {end}.",
        "spray_none": "There is no good time to spray in the next hours.",
        "tasks": "You have {n} task(s) today: {list}.",
        "no_tasks": "No tasks are due today.",
        "heavy_rain": "Heavy rain is expected {when}: {value} millimetres.",
        "heat": "Very hot {when}: up to {value} degrees.",
        "strong_wind": "Strong wind {when}: gusts of {value} kilometres per hour.",
        "nearby": "{name} was found in your village recently. Check your crop.",
        "price": "{crop} price is {price} rupees per kilo, above your target of {target}. A good time to sell.",
        "answers": "An expert answered {n} of your questions. Open your scans to read the answer.",
        "today": "today",
        "tomorrow": "tomorrow",
    },
    "ta": {
        "hello": "வணக்கம். இன்றைய உங்கள் பண்ணைச் செய்திகள்.",
        "spray_now": "இப்போது மருந்து தெளிக்க நல்ல நேரம்.",
        "spray_window": "இன்று மருந்து தெளிக்க சிறந்த நேரம் {start} முதல் {end} வரை.",
        "spray_none": "அடுத்த சில மணி நேரங்களில் தெளிக்க ஏற்ற நேரம் இல்லை.",
        "tasks": "இன்று {n} வேலை(கள்) உள்ளன: {list}.",
        "no_tasks": "இன்று செய்ய வேண்டிய வேலை எதுவும் இல்லை.",
        "heavy_rain": "{when} கனமழை எதிர்பார்க்கப்படுகிறது: {value} மில்லிமீட்டர்.",
        "heat": "{when} அதிக வெப்பம்: {value} டிகிரி வரை.",
        "strong_wind": "{when} பலத்த காற்று: மணிக்கு {value} கிலோமீட்டர்.",
        "nearby": "உங்கள் ஊரில் சமீபத்தில் {name} கண்டறியப்பட்டது. உங்கள் பயிரைச் சரிபாருங்கள்.",
        "price": "{crop} விலை கிலோவுக்கு {price} ரூபாய், உங்கள் இலக்கு {target} ரூபாயை விட அதிகம். விற்க நல்ல நேரம்.",
        "answers": "உங்கள் {n} கேள்விகளுக்கு நிபுணர் பதில் அளித்துள்ளார். ஸ்கேன்களில் பார்க்கவும்.",
        "today": "இன்று",
        "tomorrow": "நாளை",
    },
}
KIND_TA = {
    "spray": "மருந்து தெளிப்பு",
    "fertilizer": "உரம்",
    "irrigation": "நீர் பாசனம்",
    "sowing": "விதைப்பு",
    "weeding": "களை எடுப்பு",
    "harvest": "அறுவடை",
    "labour": "கூலி",
    "sale": "விற்பனை",
    "note": "குறிப்பு",
}
# Tamil names of common Tamil Nadu crops, for the spoken briefing (other crops are read as typed)
CROP_TA = {
    "tomato": "தக்காளி",
    "rice": "நெல்",
    "paddy": "நெல்",
    "banana": "வாழை",
    "potato": "உருளைக்கிழங்கு",
    "chilli": "மிளகாய்",
    "brinjal": "கத்தரிக்காய்",
    "onion": "வெங்காயம்",
    "maize": "மக்காச்சோளம்",
    "groundnut": "நிலக்கடலை",
    "sugarcane": "கரும்பு",
    "cotton": "பருத்தி",
    "turmeric": "மஞ்சள்",
    "coconut": "தேங்காய்",
    "mango": "மாம்பழம்",
    "okra": "வெண்டைக்காய்",
    "bhindi": "வெண்டைக்காய்",
    "black gram": "உளுந்து",
    "green gram": "பாசிப்பயறு",
    "beans": "பீன்ஸ்",
    "cabbage": "முட்டைக்கோஸ்",
}


def _hhmm(t: str) -> str:
    return t.split("T")[-1][:5] if t else ""


def briefing_text(
    today: dict,
    alerts: list[dict],
    language: str,
    disease_name=lambda label, lang: None,
) -> str:
    """Short spoken summary built only from the Today data; English for every language without Tamil text."""
    lang = "ta" if language == "ta" else "en"
    t = T[lang]
    parts = [t["hello"]]
    spray = today.get("spray") or {}
    if spray.get("ok"):
        if spray.get("ok_now"):
            parts.append(t["spray_now"])
        elif spray.get("best_window"):
            w = spray["best_window"]
            parts.append(
                t["spray_window"].format(start=_hhmm(w["start"]), end=_hhmm(w["end"]))
            )
        else:
            parts.append(t["spray_none"])
    tasks = today.get("reminders") or []
    if tasks:
        names = [
            f"{KIND_TA.get(e['kind'], e['kind']) if lang == 'ta' else e['kind']}"
            f"{' ' + e['product'] if e.get('product') else ''} ({e['plot']})"
            for e in tasks[:5]
        ]
        parts.append(t["tasks"].format(n=len(tasks), list=", ".join(names)))
    else:
        parts.append(t["no_tasks"])
    for a in alerts:
        if a.get("code") in ("heavy_rain", "heat", "strong_wind"):
            parts.append(
                t[a["code"]].format(
                    when=t.get(a.get("when"), a.get("when", "")),
                    value=round(a["value"]),
                )
            )
        elif a.get("code") == "price_target":
            parts.append(
                t["price"].format(
                    crop=CROP_TA.get(a["crop"].casefold(), a["crop"])
                    if lang == "ta"
                    else a["crop"],
                    price=round(a["value"]),
                    target=round(a["threshold"]),
                )
            )
    for n in (today.get("nearby") or [])[:2]:
        parts.append(
            t["nearby"].format(name=disease_name(n["label"], lang) or n["display_name"])
        )
    if today.get("answers"):
        parts.append(t["answers"].format(n=len(today["answers"])))
    return " ".join(parts)


if __name__ == "__main__":  # self-check
    assert (
        to_kg("350 kg") == 350
        and to_kg("4 quintal") == 400
        and to_kg("1.5 ton") == 1500
        and to_kg("12") == 12
    )
    assert (
        to_kg("2 bags") is None
        and to_kg("") is None
        and to_kg("250 கிலோ") == 250
        and to_kg("2,5 q") == 250
    )
    assert (
        season_of("2026-07-01") == "Kharif 2026"
        and season_of("2027-01-10") == "Rabi 2026-27"
    )
    print("ok")
