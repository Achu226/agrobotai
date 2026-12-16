"""
Photo + field check: did the weather of the 7 days before a scan favour the disease the photo model found?
Leaf spots show days after infection, so the week before the photo is what matters. It uses the same favourable-weather
rules as the 7-day forecast (weather_forecast.FORECAST_RULES). Rain and missing values come from Open-Meteo's recorded
weather at the farmer's village; temperature and humidity from the Raspberry Pi's own sensors on the days they reported
enough (they stand in the field, so they are more local). The check never changes the diagnosis: it only says whether
the conditions support it, so the farmer knows when a second look is worth it.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta

import requests

from src import store, weather_forecast
from src.field_check import spreads_in_water
from src.weather_forecast import FORECAST_RULES, _norm

DAYS = 7
MIN_READINGS_PER_DAY = 6  # fewer cannot describe a day's minimum temperature or humid spells
OPEN_METEO_MAX_PAST_DAYS = 92


def _weather_days(place: str, first: date, last: date) -> dict[str, dict]:
    """Recorded daily weather between first and last (inclusive), keyed by ISO date. {} without internet or place."""
    pos = weather_forecast.geocode(place) if place else None
    past = (date.today() - first).days + 1
    if not pos or past > OPEN_METEO_MAX_PAST_DAYS:
        return {}
    try:
        res = requests.get("https://api.open-meteo.com/v1/forecast", timeout=10, params={
            "latitude": pos[0], "longitude": pos[1], "timezone": "auto", "past_days": past, "forecast_days": 1,
            "daily": "temperature_2m_min,temperature_2m_mean,relative_humidity_2m_max,relative_humidity_2m_mean,"
                     "precipitation_sum"})
        res.raise_for_status()
        d = res.json()["daily"]
        rows = zip(d["time"], d["temperature_2m_min"], d["temperature_2m_mean"], d["relative_humidity_2m_max"],
                   d["relative_humidity_2m_mean"], d["precipitation_sum"])
        return {t: {"min_temp_c": lo, "avg_temp_c": avg, "max_humidity": rh_max, "avg_humidity": rh, "total_precip_mm": rain}
                for t, lo, avg, rh_max, rh, rain in rows
                if first.isoformat() <= t <= last.isoformat() and None not in (lo, avg, rh_max, rh, rain)}
    except (requests.exceptions.RequestException, KeyError, ValueError, TypeError):
        return {}


def _sensor_days(since: datetime, until: datetime) -> dict[str, dict]:
    """Daily temperature and humidity from every sensor box, keyed by local ISO date."""
    by_day = defaultdict(list)
    for device in store.latest_sensor_readings():
        for r in store.sensor_history(device["device_id"], since.isoformat(timespec="seconds"), limit=20000,
                                      until_iso=until.isoformat(timespec="seconds")):
            t, rh = r["readings"].get("air_temp_c"), r["readings"].get("humidity_pct")
            if t is not None and rh is not None:
                by_day[datetime.fromisoformat(r["received_at"]).astimezone().date().isoformat()].append((t, rh))
    return {day: {"min_temp_c": min(t for t, _ in v), "avg_temp_c": sum(t for t, _ in v) / len(v),
                  "max_humidity": max(h for _, h in v), "avg_humidity": sum(h for _, h in v) / len(v)}
            for day, v in by_day.items() if len(v) >= MIN_READINGS_PER_DAY}


def days_before(at: datetime, place: str) -> tuple[list[dict], dict]:
    """The DAYS full days before `at`, merged from weather and sensors, plus where the numbers came from."""
    at = at.astimezone()
    last = at.date() - timedelta(days=1)
    first = last - timedelta(days=DAYS - 1)
    start = datetime.combine(first, datetime.min.time()).astimezone()
    weather, sensors = _weather_days(place, first, last), _sensor_days(start, at)
    days = []
    for day in sorted(set(weather) | set(sensors)):
        merged = weather.get(day, {}) | sensors.get(day, {})
        merged.setdefault("total_precip_mm", 0.0)  # sensor-only day: no rain gauge, so rain-driven rules stay unmet
        days.append(merged | {"date": day})
    return days, {"weather_days": len(weather), "sensor_days": len(sensors),
                  "rain_known": all(d["date"] in weather for d in days)}


def check(scan: dict, place: str) -> dict:
    """{"ok": False, "code"} or {"ok": True, "verdict", ...}. Verdicts for a disease: fits (2+ favourable days),
    weak (1), does_not_fit (0), not_weather (virus / mite: weather does not drive it), no_rule. For a healthy
    leaf: watch (weather favoured some disease on 2+ days) or calm."""
    state, label = scan.get("disease_state"), scan.get("disease_label")
    if state not in ("disease_detected", "no_disease_detected"):
        return {"ok": False, "code": "not_sure"}
    days, source = days_before(datetime.fromisoformat(scan["received_at"]), place)
    if not days:
        return {"ok": False, "code": "no_location" if not place else "no_data"}
    favoured = {name: sum(bool(rule(d)) for d in days) for name, rule in FORECAST_RULES.items()}
    base = {"ok": True, "days": len(days), **source}
    if state == "no_disease_detected":
        watch = sorted(name for name, n in favoured.items() if n >= 2)
        return base | {"verdict": "watch" if watch else "calm", "favoured": watch}
    rule = next((name for name in FORECAST_RULES if _norm(name) in _norm(label or "")), None)
    if rule is None:
        return base | {"verdict": "no_rule" if spreads_in_water(label) else "not_weather"}
    n = favoured[rule]
    return base | {"verdict": "fits" if n >= 2 else "weak" if n == 1 else "does_not_fit", "disease": rule,
                   "favourable_days": n}
