from datetime import date

from fastapi.testclient import TestClient

import server
from src import weather_forecast
from src.weather_forecast import FORECAST_RULES
from tests.conftest import LAN_PHONE
from tests.test_api_v1 import _admin_headers, _analyze, _install_both, _register


def _day(day, t, rh, rain):
    return {
        "date": day,
        "min_temp_c": t - 4,
        "avg_temp_c": t,
        "max_temp_c": t + 5,
        "avg_humidity": rh,
        "max_humidity": min(rh + 8, 100),
        "total_precip_mm": rain,
    }


def test_rice_blast_rule_needs_mild_and_wet():
    assert FORECAST_RULES["Rice Blast"](_day("d", 25, 92, 4))
    assert not FORECAST_RULES["Rice Blast"](_day("d", 25, 60, 0))  # dry
    assert not FORECAST_RULES["Rice Blast"](_day("d", 33, 92, 4))  # too hot


def test_seven_day_forecast_lists_favoured_diseases_per_day(monkeypatch):
    forecast = [
        _day(f"2026-12-0{i}", t, rh, rain)
        for i, (t, rh, rain) in enumerate(
            [
                (25, 92, 4),
                (27, 65, 0),
                (18, 95, 3),
                (25, 60, 0),
                (25, 60, 0),
                (25, 60, 0),
                (25, 60, 0),
                (25, 60, 0),
            ],
            1,
        )
    ]
    monkeypatch.setattr(
        weather_forecast.WeatherService,
        "get_weather_data",
        lambda self, location: {"ok": True, "location": "Salem", "forecast": forecast},
    )
    phone = TestClient(server.app, client=LAN_PHONE)
    me, _ = _register(phone, username="risk_me", location="Salem")
    body = phone.get("/api/v1/disease-risk/forecast", headers=me).json()
    assert body["ok"] and body["location"] == "Salem" and len(body["days"]) == 7
    assert "Rice Blast" in body["days"][0]["favourable"] and body["days"][1][
        "favourable"
    ] == ["Powdery Mildew"]
    assert "Late Blight" in body["days"][2]["favourable"]
    nowhere, _ = _register(phone, username="risk_none", location="")
    assert (
        phone.get("/api/v1/disease-risk/forecast", headers=nowhere).json()["code"]
        == "no_location"
    )


def test_admin_analytics_counts_scans_conditions_and_agreement():
    phone = TestClient(server.app, client=LAN_PHONE)
    _install_both()
    farmer, _ = _register(phone, username="ana_farmer", location="Erode")
    ids = [_analyze(phone, farmer).json()["scan"]["id"] for _ in range(3)]
    admin = _admin_headers(phone)
    phone.post(
        f"/api/v1/scans/{ids[0]}/review", headers=admin, json={"decision": "approved"}
    )
    phone.post(
        f"/api/v1/scans/{ids[1]}/review",
        headers=admin,
        json={"decision": "rejected", "comment": "no"},
    )
    body = phone.get("/api/v1/admin/analytics?days=30", headers=admin).json()
    assert body["scans_per_day"] == [{"date": date.today().isoformat(), "scans": 3}]
    assert (
        body["top_conditions"][0]["location"] == "Erode"
        and body["top_conditions"][0]["count"] == 3
    )
    assert body["top_conditions"][0]["display_name"]
    assert (
        body["expert_agreement"][0]["reviewed"] == 2
        and body["expert_agreement"][0]["agree_pct"] == 50.0
    )
    assert phone.get("/api/v1/admin/analytics", headers=farmer).status_code == 403
