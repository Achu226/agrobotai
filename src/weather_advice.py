"""Field advice from the free weather forecast alone (no sensors).

warnings(): heavy rain, heat and strong wind for today and tomorrow, using India Meteorological Department
  thresholds (heavy rain >= 64.5 mm/day, heat wave >= 40 C in the plains) and 50 km/h gusts.
water_need(): FAO-56 water balance for the next 7 days: crop water use = reference evaporation (ET0) x crop factor
  (mid-season Kc), minus 80% of the forecast rain. Approximate: soil type, crop stage and irrigation method change it.
"""

from __future__ import annotations

HEAVY_RAIN_MM = 64.5
HEAT_C = 40.0
GUST_KPH = 50.0
LITRES_PER_MM_ACRE = 4046.86  # 1 mm of water over 1 acre
EFFECTIVE_RAIN = 0.8

# FAO-56 mid-season crop coefficients (Kc mid)
CROP_FACTOR = {
    "Rice (Paddy)": 1.20,
    "Tomato": 1.15,
    "Potato": 1.15,
    "Bell Pepper": 1.05,
    "Green Chilli": 1.05,
    "Brinjal": 1.05,
    "Corn (Maize)": 1.20,
    "Banana": 1.10,
    "Soybean": 1.15,
    "Cotton": 1.15,
    "Sugarcane": 1.25,
    "Wheat": 1.15,
    "Groundnut": 1.15,
    "Grape": 0.85,
    "Apple": 0.95,
    "Orange": 0.70,
    "Strawberry": 0.85,
    "Squash": 1.00,
}


def warnings(forecast: list[dict]) -> list[dict]:
    """Codes + real values for today and tomorrow; empty when the forecast is calm or missing."""
    out = []
    for when, d in zip(("today", "tomorrow"), forecast[:2]):
        checks = (
            ("heavy_rain", d.get("total_precip_mm"), HEAVY_RAIN_MM),
            ("heat", d.get("max_temp_c"), HEAT_C),
            ("strong_wind", d.get("max_gust_kph"), GUST_KPH),
        )
        for code, value, limit in checks:
            if value is not None and value >= limit:
                out.append(
                    {
                        "code": code,
                        "device": f"weather-{when}",
                        "when": when,
                        "date": d.get("date"),
                        "value": round(float(value), 1),
                        "threshold": limit,
                    }
                )
    return out


def water_need(forecast: list[dict], crop: str | None) -> dict | None:
    """7-day water balance in mm and litres per acre; None without evaporation data."""
    days = [d for d in forecast[:7] if d.get("et0_mm") is not None]
    if not days:
        return None
    kc = CROP_FACTOR.get(crop or "", 1.0)
    et0 = sum(float(d["et0_mm"]) for d in days)
    rain = sum(float(d.get("total_precip_mm") or 0) for d in days)
    need = max(0.0, et0 * kc - EFFECTIVE_RAIN * rain)
    return {
        "days": len(days),
        "crop": crop if crop in CROP_FACTOR else None,
        "crop_factor": kc,
        "et0_mm": round(et0, 1),
        "crop_use_mm": round(et0 * kc, 1),
        "rain_mm": round(rain, 1),
        "net_need_mm": round(need, 1),
        "litres_per_acre": round(need * LITRES_PER_MM_ACRE, -2),
        "note": "Approximate (FAO-56): soil, crop stage and watering method change the real need.",
    }


if __name__ == "__main__":
    calm = {
        "date": "d",
        "total_precip_mm": 3,
        "max_temp_c": 33,
        "max_gust_kph": 20,
        "et0_mm": 5,
    }
    storm = {
        "date": "d",
        "total_precip_mm": 80,
        "max_temp_c": 41,
        "max_gust_kph": 55,
        "et0_mm": 2,
    }
    assert warnings([calm, calm]) == []
    assert [w["code"] for w in warnings([calm, storm])] == [
        "heavy_rain",
        "heat",
        "strong_wind",
    ]
    assert water_need([calm] * 7, "Tomato")["net_need_mm"] == round(
        35 * 1.15 - 0.8 * 21, 1
    )
    assert water_need([storm] * 7, "Tomato")["net_need_mm"] == 0.0
    assert water_need([{"date": "d"}], None) is None
    print("ok")
