"""Crop-insurance premium (PMFBY) and the labour book, from the farmer's own numbers.

PMFBY farmer share of the premium (Pradhan Mantri Fasal Bima Yojana operational guidelines):
  Kharif food and oilseed crops 2%, Rabi food and oilseed crops 1.5%, annual commercial / horticultural crops 5%
  of the sum insured. The government pays the rest of the premium. The sum insured per acre (scale of finance) is set
  per district and crop; the farmer takes it from the bank, the Common Service Centre or pmfby.gov.in.
"""

from __future__ import annotations

FARMER_SHARE = {"kharif": 0.02, "rabi": 0.015, "commercial": 0.05}


def insurance_premium(season: str, sum_insured_per_acre: float, acres: float) -> dict:
    share = FARMER_SHARE[season]
    total = sum_insured_per_acre * acres
    return {
        "season": season,
        "farmer_share_pct": share * 100,
        "sum_insured": round(total, 2),
        "farmer_pays": round(total * share, 2),
        "farmer_pays_per_acre": round(sum_insured_per_acre * share, 2),
        "note": "The government pays the rest of the premium. Enrol through your bank, the Common Service Centre or "
        "pmfby.gov.in before the cut-off date for your season.",
    }


def labour_book(entries: list[dict]) -> list[dict]:
    """Diary entries of kind 'labour' (item = worker name, quantity = days, amount = wages paid), per worker."""
    workers: dict[str, dict] = {}
    for e in entries:
        if e.get("kind") != "labour":
            continue
        name = (e.get("product") or "").strip() or "Not named"
        w = workers.setdefault(
            name.casefold(),
            {
                "name": name,
                "days": 0.0,
                "paid": 0.0,
                "entries": 0,
                "last": e["done_on"],
            },
        )
        try:
            w["days"] += float(str(e.get("quantity") or "").split()[0])
        except (ValueError, IndexError):
            pass  # quantity not a number of days: count the entry, not the days
        w["paid"] += e.get("cost") or 0
        w["entries"] += 1
        w["last"] = max(w["last"], e["done_on"])
    return sorted(workers.values(), key=lambda w: -w["paid"])


if __name__ == "__main__":
    p = insurance_premium("kharif", 40000, 2.5)
    assert (
        p["sum_insured"] == 100000
        and p["farmer_pays"] == 2000
        and p["farmer_pays_per_acre"] == 800
    )
    assert insurance_premium("commercial", 10000, 1)["farmer_pays"] == 500
    book = labour_book(
        [
            {
                "kind": "labour",
                "product": "Murugan",
                "quantity": "2 days",
                "cost": 1000,
                "done_on": "2026-11-01",
            },
            {
                "kind": "labour",
                "product": "murugan",
                "quantity": "1",
                "cost": 500,
                "done_on": "2026-11-03",
            },
            {
                "kind": "labour",
                "product": "Selvi",
                "quantity": "half",
                "cost": 300,
                "done_on": "2026-11-02",
            },
            {
                "kind": "spray",
                "product": "Mancozeb",
                "cost": 400,
                "done_on": "2026-11-02",
            },
        ]
    )
    assert [(w["name"], w["days"], w["paid"], w["entries"]) for w in book] == [
        ("Murugan", 3.0, 1500, 2),
        ("Selvi", 0.0, 300, 1),
    ]
    print("ok")
