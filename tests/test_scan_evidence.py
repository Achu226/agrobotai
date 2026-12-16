import json
from datetime import datetime, timedelta

from src import scan_evidence, store

SCAN_AT = datetime(2026, 3, 10, 12, 0).astimezone()
COOL_WET = {"min_temp_c": 14, "avg_temp_c": 18, "max_humidity": 98, "avg_humidity": 92, "total_precip_mm": 4}
HOT_DRY = {"min_temp_c": 24, "avg_temp_c": 33, "max_humidity": 55, "avg_humidity": 35, "total_precip_mm": 0}


def _weather(monkeypatch, day: dict | None):
    def fake(place, first, last):
        if not place or day is None:
            return {}
        return {(first + timedelta(days=i)).isoformat(): dict(day) for i in range((last - first).days + 1)}
    monkeypatch.setattr(scan_evidence, "_weather_days", fake)


def _scan(state="disease_detected", label="Tomato_Late_blight"):
    return {"disease_state": state, "disease_label": label, "received_at": SCAN_AT.isoformat()}


def test_cool_wet_week_fits_late_blight(monkeypatch):
    _weather(monkeypatch, COOL_WET)
    out = scan_evidence.check(_scan(), "Ooty")
    assert out["verdict"] == "fits" and out["disease"] == "Late Blight" and out["favourable_days"] == 7
    assert out["days"] == 7 and out["weather_days"] == 7 and out["rain_known"] is True


def test_hot_dry_week_does_not_fit_late_blight(monkeypatch):
    _weather(monkeypatch, HOT_DRY)
    out = scan_evidence.check(_scan(), "Chennai")
    assert out["verdict"] == "does_not_fit" and out["favourable_days"] == 0


def test_virus_is_not_judged_by_weather(monkeypatch):
    _weather(monkeypatch, COOL_WET)
    assert scan_evidence.check(_scan(label="Tomato__Tomato_mosaic_virus"), "Ooty")["verdict"] == "not_weather"


def test_healthy_leaf_after_wet_week_says_watch(monkeypatch):
    _weather(monkeypatch, COOL_WET)
    out = scan_evidence.check(_scan(state="no_disease_detected", label="Tomato_healthy"), "Ooty")
    assert out["verdict"] == "watch" and "Late Blight" in out["favoured"]


def test_unsure_scan_and_missing_place(monkeypatch):
    _weather(monkeypatch, COOL_WET)
    assert scan_evidence.check(_scan(state="uncertain"), "Ooty") == {"ok": False, "code": "not_sure"}
    assert scan_evidence.check(_scan(), "") == {"ok": False, "code": "no_location"}
    _weather(monkeypatch, None)
    assert scan_evidence.check(_scan(), "Ooty") == {"ok": False, "code": "no_data"}


def test_field_sensors_replace_village_temperature(monkeypatch):
    _weather(monkeypatch, None)  # no internet: only the Pi's readings
    store.migrate()
    with store.connect() as conn:
        for day in range(1, 4):
            for hour in range(8):  # 8 readings a day, cool and humid
                at = SCAN_AT - timedelta(days=day) + timedelta(hours=hour - 6)
                conn.execute("INSERT INTO sensor_readings (device_id, received_at, readings_json) VALUES ('pi', ?, ?)",
                             (at.isoformat(timespec="seconds"), json.dumps({"air_temp_c": 16 + hour % 3, "humidity_pct": 93})))
    out = scan_evidence.check(_scan(), "")
    assert out["verdict"] == "fits" and out["sensor_days"] == 3 and out["weather_days"] == 0
    assert out["rain_known"] is False
