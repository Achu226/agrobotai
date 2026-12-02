import json
from datetime import date

import pytest
from fastapi.testclient import TestClient

import server
from src import api_v1, weather_forecast
from tests.conftest import LAN_PHONE
from tests.test_api_v1 import _admin_headers, _analyze, _install_both, _register


@pytest.fixture()
def phone(monkeypatch):
    # No internet in tests: the weather service reports "unavailable", as it does on a farm without signal
    monkeypatch.setattr(
        weather_forecast.WeatherService,
        "get_weather_data",
        lambda self, location: {
            "ok": False,
            "code": "weather_unavailable",
            "error": "offline",
        },
    )
    return TestClient(server.app, client=LAN_PHONE)


def test_today_summarises_only_my_real_data(phone):
    _install_both()
    me, _ = _register(phone, username="me_salem", location="Salem")
    neighbour, _ = _register(phone, username="neighbour", location="Salem")
    today = date.today().isoformat()
    base = {"plot": "North", "kind": "spray", "cost": 250, "done_on": today}
    phone.post("/api/v1/diary", headers=me, json=base | {"remind_on": today})
    phone.post("/api/v1/diary", headers=me, json=base | {"kind": "sale", "cost": 9000})
    phone.post(
        "/api/v1/diary", headers=me, json=base | {"done_on": "2020-01-01", "cost": 77}
    )  # old: not this week
    phone.post(
        "/api/v1/diary", headers=neighbour, json=base | {"cost": 5000}
    )  # someone else's money
    _analyze(phone, me)
    _analyze(phone, neighbour)
    body = phone.get("/api/v1/today", headers=me).json()
    assert body["week"] == {"scans": 1, "spent": 250, "earned": 9000}
    assert [r["plot"] for r in body["reminders"]] == ["North"]
    assert [a["count"] for a in body["nearby"]] == [1]  # the neighbour's scan, not mine
    assert (
        body["spray"]["ok"] is False and body["spray"]["code"] == "weather_unavailable"
    )  # never a guessed verdict
    assert phone.get("/api/v1/today").status_code == 401


def test_pi_health_warnings():
    assert (
        api_v1.device_alerts(
            {
                "hostname": "pi",
                "cpu_temp_c": 60.0,
                "power": {"under_voltage_now": False},
            }
        )
        == []
    )
    hot = api_v1.device_alerts(
        {"hostname": "pi", "cpu_temp_c": 81.5, "power": {"under_voltage_now": True}}
    )
    assert [a["code"] for a in hot] == ["pi_hot", "pi_low_power"] and hot[0][
        "value"
    ] == 81.5
    assert (
        api_v1.device_alerts({"hostname": "laptop", "cpu_temp_c": None, "power": None})
        == []
    )  # a laptop reports neither


def test_outbreak_map_positions(phone, monkeypatch):
    from src import weather_forecast

    monkeypatch.setattr(
        weather_forecast, "geocode", lambda name: {"Erode": (11.34, 77.72)}.get(name)
    )
    _install_both()
    farmer, _ = _register(phone, username="map_farmer", location="Erode")
    lost, _ = _register(phone, username="map_lost", location="Nowhereville")
    _analyze(phone, farmer)
    _analyze(phone, lost)
    body = phone.get("/api/v1/admin/outbreaks", headers=_admin_headers(phone)).json()
    assert body["coords"] == {"Erode": [11.34, 77.72], "Nowhereville": None}


def test_admin_outbreak_export(phone):
    _install_both()
    farmer, _ = _register(phone, username="farmer_erode", location="Erode")
    _analyze(phone, farmer)
    res = phone.get("/api/v1/admin/outbreaks.csv", headers=_admin_headers(phone))
    lines = res.text.lstrip("﻿").splitlines()
    assert lines[0] == "Village / place,Condition,Type,Confirmed scans,Last seen"
    assert lines[1].startswith("Erode,Tomato Early Blight,disease,1,")
    assert phone.get("/api/v1/admin/outbreaks.csv", headers=farmer).status_code == 403


def test_ask_an_expert_round_trip(phone):
    _install_both()
    me, _ = _register(phone, username="asker_farmer")
    other, _ = _register(phone, username="other_farmer")
    scan_id = _analyze(phone, me).json()["scan"]["id"]
    assert (
        phone.post(
            f"/api/v1/scans/{scan_id}/ask",
            headers=other,
            json={"question": "Is this blight?"},
        ).status_code
        == 404
    )
    assert (
        phone.post(
            f"/api/v1/scans/{scan_id}/ask", headers=me, json={"question": "  "}
        ).status_code
        == 422
    )
    asked = phone.post(
        f"/api/v1/scans/{scan_id}/ask",
        headers=me,
        json={"question": "Is this blight? Leaves are yellow."},
    )
    assert asked.status_code == 200 and asked.json()["scan"]["question"].startswith(
        "Is this blight"
    )
    admin = _admin_headers(phone)
    waiting = phone.get(
        "/api/v1/scans?asked=true&review_status=pending", headers=admin
    ).json()["scans"]
    assert [s["id"] for s in waiting] == [scan_id]
    assert (
        phone.get("/api/v1/today", headers=me).json()["answers"] == []
    )  # not answered yet
    phone.post(
        f"/api/v1/scans/{scan_id}/review",
        headers=admin,
        json={"decision": "approved", "comment": "Yes, early blight."},
    )
    answers = phone.get("/api/v1/today", headers=me).json()["answers"]
    assert answers == [
        {
            "scan_id": scan_id,
            "question": "Is this blight? Leaves are yellow.",
            "answer": "Yes, early blight.",
            "decision": "approved",
        }
    ]
    assert phone.get("/api/v1/today", headers=other).json()["answers"] == []


def test_crop_calendar_saves_dated_reminders(phone):
    me, _ = _register(phone, username="calendar_farmer")
    crops = phone.get("/api/v1/calendar", headers=me).json()["crops"]
    assert "Rice (Paddy)" in crops and "Tomato" in crops
    preview = phone.get(
        "/api/v1/calendar?crop=Rice (Paddy)&sown_on=2026-06-01", headers=me
    ).json()
    assert preview["harvest_on"] == "2026-09-29"
    assert {
        "day": 21,
        "date": "2026-06-22",
        "kind": "fertilizer",
        "task": "First nitrogen top dressing (tillering)",
    } in preview["tasks"]
    assert (
        phone.get("/api/v1/diary", headers=me).json()["entries"] == []
    )  # a preview saves nothing
    saved = phone.post(
        "/api/v1/calendar",
        headers=me,
        json={
            "plot": "East field",
            "crop": "Rice (Paddy)",
            "sown_on": "2026-06-01",
            "language": "ta",
        },
    )
    assert saved.status_code == 201
    entries = phone.get("/api/v1/diary", headers=me).json()["entries"]
    assert len(entries) == len(preview["tasks"])
    assert all(
        e["remind_on"] == e["done_on"] and e["plot"] == "East field" for e in entries
    )
    assert any("தூர் கட்டும்" in e["note"] for e in entries)  # Tamil task text
    assert (
        phone.post(
            "/api/v1/calendar",
            headers=me,
            json={"plot": "x", "crop": "Wheat", "sown_on": "2026-06-01"},
        ).status_code
        == 422
    )
    assert (
        phone.post(
            "/api/v1/calendar",
            headers=me,
            json={"plot": "x", "crop": "Tomato", "sown_on": "2026-02-30"},
        ).status_code
        == 422
    )


def test_weather_warnings_and_water_balance(phone, monkeypatch):
    storm = {
        "date": "2026-12-01",
        "total_precip_mm": 90,
        "max_temp_c": 31,
        "max_gust_kph": 20,
        "et0_mm": 2,
        "chance_of_rain": 95,
    }
    dry = {
        "date": "2026-12-02",
        "total_precip_mm": 0,
        "max_temp_c": 34,
        "max_gust_kph": 15,
        "et0_mm": 6,
        "chance_of_rain": 0,
    }
    monkeypatch.setattr(
        weather_forecast.WeatherService,
        "get_weather_data",
        lambda self, location: {"ok": True, "forecast": [storm] + [dry] * 6},
    )
    me, _ = _register(phone, username="rain_farmer", location="Salem")
    codes = [
        (a["code"], a["when"])
        for a in phone.get("/api/v1/alerts", headers=me).json()["alerts"]
    ]
    assert ("heavy_rain", "today") in codes
    nowhere, _ = _register(phone, username="no_place")
    assert not [
        a
        for a in phone.get("/api/v1/alerts", headers=nowhere).json()["alerts"]
        if a["device"].startswith("weather")
    ]
    wb = phone.get("/api/v1/irrigation?crop=Tomato", headers=me).json()["water_balance"]
    assert (
        wb["crop_factor"] == 1.15 and wb["et0_mm"] == 38.0 and wb["net_need_mm"] == 0.0
    )  # 90 mm of rain covers it


def test_season_report_pdf_has_money_diary_and_scans(phone):
    _install_both()
    me, _ = _register(phone, username="season_farmer", location="Erode")
    other, _ = _register(phone, username="season_other")
    phone.post(
        "/api/v1/diary",
        headers=me,
        json={
            "plot": "North",
            "kind": "fertilizer",
            "cost": 1200,
            "done_on": "2026-06-05",
        },
    )
    phone.post(
        "/api/v1/diary",
        headers=me,
        json={"plot": "North", "kind": "sale", "cost": 9000, "done_on": "2026-09-30"},
    )
    phone.post(
        "/api/v1/diary",
        headers=me,
        json={"plot": "South", "kind": "spray", "cost": 999, "done_on": "2026-06-06"},
    )
    _analyze(phone, me, plot="North")
    res = phone.get("/api/v1/plots/report.pdf?plot=North", headers=me)
    assert res.status_code == 200 and res.content.startswith(b"%PDF")
    text = res.content.decode("latin-1")
    assert (
        "9,000" in text and "7,800" in text and "1,200" in text and "999" not in text
    )  # only this plot
    assert (
        phone.get("/api/v1/plots/report.pdf?plot=North", headers=other).status_code
        == 404
    )  # not their plot
    assert (
        phone.get(
            "/api/v1/plots/report.pdf?plot=North&since=2099-01-01", headers=me
        ).status_code
        == 404
    )
    # A Tamil plot name (the website's bulk check default "ஆய்வு <date>") once crashed the download header
    phone.post(
        "/api/v1/diary",
        headers=me,
        json={
            "plot": "ஆய்வு 2026",
            "kind": "spray",
            "cost": 10,
            "done_on": "2026-06-07",
        },
    )
    res = phone.get("/api/v1/plots/report.pdf?plot=ஆய்வு 2026", headers=me)
    assert res.status_code == 200 and "2026" in res.headers["content-disposition"]


def test_soil_card_reader_returns_only_checked_numbers(phone, monkeypatch):
    from src import soil_card
    from tests.conftest import jpeg_bytes, leaf_image

    class Res:
        status_code = 200

        def __init__(self, content):
            self.content = content

        def json(self):
            return {"message": {"content": self.content}}

    card = '{"is_soil_card": true, "recommended": {"n": 50, "p2o5": 25, "k2o": 9999, "per": "acre"}}'
    seen = {"what": '"A Soil Health Card from the Government of India"'}
    asked = []

    def fake_post(url, **kw):
        prompt = kw["json"]["messages"][0]["content"]
        asked.append(prompt)
        assert kw["json"]["messages"][0]["images"] and kw["json"]["format"] == "json"
        return Res(
            '{"what": ' + seen["what"] + ', "heading": ""}'
            if prompt == soil_card.CHECK_PROMPT
            else card
        )

    monkeypatch.setattr("httpx.post", fake_post)
    me, _ = _register(phone, username="soil_card_farmer")
    files = {"file": ("card.jpg", jpeg_bytes(leaf_image(1)), "image/jpeg")}
    body = phone.post("/api/v1/soil-card", headers=me, files=files).json()
    assert body["recommended"] == {
        "n": 50,
        "p2o5": 25,
        "k2o": None,
        "per": "acre",
    }  # 9999 is out of range
    assert asked == [soil_card.CHECK_PROMPT, soil_card.PROMPT]
    seen["what"] = (
        '"An electricity bill"'  # not a soil card: no numbers are read at all
    )
    asked.clear()
    body = phone.post("/api/v1/soil-card", headers=me, files=files).json()
    assert (
        body["is_soil_card"] is False
        and body["recommended"]["n"] is None
        and asked == [soil_card.CHECK_PROMPT]
    )


def test_family_phones_share_one_farm_account(phone):
    """Family sharing = the same account signed in on several phones: each keeps its own login, same diary."""
    _register(phone, username="family_farm", password="family-pass-1")
    creds = {"username": "family_farm", "password": "family-pass-1"}
    logins = [
        phone.post("/api/v1/auth/login", json=creds).json()["token"] for _ in range(3)
    ]
    heads = [{"Authorization": f"Bearer {t}"} for t in logins]
    phone.post(
        "/api/v1/diary",
        headers=heads[0],
        json={"plot": "North", "kind": "weeding", "done_on": "2026-06-01"},
    )
    assert all(
        len(phone.get("/api/v1/diary", headers=h).json()["entries"]) == 1 for h in heads
    )


def test_phone_model_endpoints(phone, monkeypatch, tmp_path):
    from src import config

    me, _ = _register(phone, username="offline_phone")
    monkeypatch.setattr(config, "MODELS_DIR", tmp_path)
    assert phone.get("/api/v1/phone-model/info", headers=me).json() == {
        "available": False
    }
    assert phone.get("/api/v1/phone-model", headers=me).status_code == 404
    (tmp_path / "phone").mkdir()
    (tmp_path / "phone" / "disease_model_phone.onnx").write_bytes(b"onnx-bytes")
    (tmp_path / "phone" / "disease_model.json").write_text(
        json.dumps({"classes": list(config.DISEASE_CLASSES.values())})
    )
    info = phone.get("/api/v1/phone-model/info", headers=me).json()
    assert (
        info["available"]
        and info["size"] == 10
        and info["threshold"] == config.DISEASE_UNCERTAIN_THRESHOLD
    )
    assert (
        info["crops"]["Tomato_Early_blight"] == "Tomato"
        and info["other_plant"] == "Other_plant"
    )
    assert phone.get("/api/v1/phone-model", headers=me).content == b"onnx-bytes"
    assert phone.get("/api/v1/phone-model").status_code == 401
    (tmp_path / "phone" / "disease_model.json").write_text(
        json.dumps({"classes": ["old"]})
    )
    assert phone.get("/api/v1/phone-model/info", headers=me).json() == {
        "available": False
    }  # stale phone model


def test_insurance_premium_and_labour_book(phone):
    me, _ = _register(phone, username="money_farmer")
    p = phone.get(
        "/api/v1/insurance-premium?season=rabi&sum_insured_per_acre=30000&acres=2",
        headers=me,
    ).json()
    assert p["farmer_pays"] == 900 and p["farmer_share_pct"] == 1.5
    assert (
        phone.get(
            "/api/v1/insurance-premium?season=summer&sum_insured_per_acre=1", headers=me
        ).status_code
        == 422
    )
    for q, c in (("2", 1000), ("1", 500)):
        phone.post(
            "/api/v1/diary",
            headers=me,
            json={
                "plot": "North",
                "kind": "labour",
                "product": "Murugan",
                "quantity": q,
                "cost": c,
                "done_on": "2026-11-01",
            },
        )
    workers = phone.get("/api/v1/labour", headers=me).json()["workers"]
    assert [(w["name"], w["days"], w["paid"]) for w in workers] == [
        ("Murugan", 3.0, 1500)
    ]


def test_guides_and_rotation_are_public(phone):
    g = phone.get("/api/v1/guides?language=ta").json()
    assert (
        g["language"] == "ta"
        and len(g["spray_safety"]) >= 6
        and any("PM-KISAN" in s["name"] or "கிசான்" in s["name"] for s in g["schemes"])
    )
    r = phone.get("/api/v1/rotation?last_crop=Tomato").json()
    assert "Potato" in r["avoid"] and r["why"]["ta"]
    assert phone.get("/api/v1/rotation?last_crop=Mango").status_code == 422


def test_plot_qr_sticker_and_public_library(phone):
    me, _ = _register(phone, username="qr_farmer")
    res = phone.get("/api/v1/plots/qr.svg?plot=North field", headers=me)
    assert (
        res.status_code == 200
        and res.headers["content-type"].startswith("image/svg+xml")
        and b"<svg" in res.content
    )
    assert res.headers["x-plot-link"].endswith("/#farm&plot=North%20field")
    assert phone.get("/api/v1/plots/qr.svg?plot=North").status_code == 401
    assert (
        phone.get("/api/v1/library?language=en").status_code == 200
    )  # public fact sheets for the website page


def test_readers_refuse_wrong_photos_and_draft_diary(phone, monkeypatch):
    from src import photo_reader
    from tests.conftest import jpeg_bytes, leaf_image

    _install_both()
    me, _ = _register(phone, username="reader_farmer")
    other, _ = _register(phone, username="reader_other")
    monkeypatch.setattr(
        photo_reader,
        "_ask",
        lambda prompt, jpeg, model: {"what": "A green leaf", "heading": ""},
    )
    files = {"file": ("x.jpg", jpeg_bytes(leaf_image(1)), "image/jpeg")}
    assert (
        phone.post("/api/v1/read/bill", headers=me, files=files).json()["is_bill"]
        is False
    )
    assert (
        phone.post("/api/v1/read/pesticide", headers=me, files=files).json()["is_label"]
        is False
    )
    scan_id = _analyze(phone, me).json()["scan"]["id"]
    assert (
        phone.post(
            "/api/v1/read/pesticide",
            headers=other,
            files=files,
            data={"scan_id": scan_id},
        ).status_code
        == 404
    )  # not your scan
    answers = iter(
        [
            {"what": "A pesticide bottle label", "heading": "SOILSHIELD"},
            {
                "product": "SoilShield",
                "active_ingredients": [{"name": "Phorate", "percent": "10%"}],
                "type": "insecticide",
                "waiting_days": 30,
            },
        ]
    )
    monkeypatch.setattr(photo_reader, "_ask", lambda prompt, jpeg, model: next(answers))
    r = phone.post(
        "/api/v1/read/pesticide", headers=me, files=files, data={"scan_id": scan_id}
    ).json()
    assert (
        r["banned"] == ["Phorate"]
        and r["waiting_days"] == 30
        and r["fit"]["verdict"] == "wrong_type"
    )  # insecticide vs blight
    monkeypatch.setattr(
        "src.farm_advisor._complete",
        lambda messages, max_tokens, json_mode=False: (
            '{"kind": "fertilizer", "product": "urea", "cost": 500, "days_ago": 0}',
            "test-model",
        ),
    )
    d = phone.post(
        "/api/v1/diary/from-text", headers=me, json={"text": "spent 500 on urea today"}
    ).json()
    assert d["kind"] == "fertilizer" and d["cost"] == 500 and d["product"] == "urea"
    assert (
        phone.get("/api/v1/diary", headers=me).json()["entries"] == []
    )  # a draft is never saved by itself


def test_pi_update_is_admin_only_single_and_uses_configured_host(
    phone, monkeypatch, tmp_path
):
    from src import config, pi_update

    farmer, _ = _register(phone, username="not_admin")
    admin = _admin_headers(phone)
    assert phone.post("/api/v1/admin/pi/update", headers=farmer).status_code == 403
    monkeypatch.setattr(pi_update, "LOG", tmp_path / "pi_update.log")
    monkeypatch.setattr(pi_update.os, "name", "nt")
    monkeypatch.setattr(config, "PI_URL", "")
    assert (
        "PI_URL" in phone.post("/api/v1/admin/pi/update", headers=admin).json()["error"]
    )
    monkeypatch.setattr(config, "PI_URL", "http://192.168.1.20:8000")
    calls = []

    class FakeProc:
        returncode = 0

        def __init__(self, args, **kw):
            calls.append(args)
            kw["stdout"].write("ALL CHECKS PASSED\n")
            kw["stdout"].flush()
            self.done = False

        def poll(self):
            return 0 if self.done else None

    monkeypatch.setattr(pi_update.subprocess, "Popen", FakeProc)
    monkeypatch.setattr(
        pi_update,
        "_state",
        {"proc": None, "started_at": None, "finished_at": None, "host": None},
    )
    first = phone.post("/api/v1/admin/pi/update", headers=admin).json()
    assert (
        first["started"]
        and first["running"]
        and calls[0][-3:] == ["-PiHost", "192.168.1.20", "-UpdateOnly"]
    )
    assert (
        phone.post("/api/v1/admin/pi/update", headers=admin).json()["error"]
        == "An update is already running."
    )
    pi_update._state["proc"].done = True
    done = phone.get("/api/v1/admin/pi/update", headers=admin).json()
    assert (
        not done["running"]
        and done["passed"]
        and done["exit_code"] == 0
        and len(calls) == 1
    )


def test_produce_quality_and_banana_nutrient(phone, monkeypatch):
    from src import extra_models
    from tests.conftest import jpeg_bytes, leaf_image

    me, _ = _register(phone, username="produce_farmer")
    files = {"file": ("x.jpg", jpeg_bytes(leaf_image(1)), "image/jpeg")}
    monkeypatch.setattr(extra_models, "classify", lambda name, img: None)
    assert (
        phone.post("/api/v1/produce-quality", headers=me, files=files).status_code
        == 503
    )  # model not installed
    monkeypatch.setattr(
        extra_models,
        "classify",
        lambda name, img: {"label": "rotten", "confidence": 97.0, "top": []},
    )
    r = phone.post(
        "/api/v1/produce-quality", headers=me, files=files, data={"language": "ta"}
    ).json()
    assert r["label"] == "rotten" and "அழுகியது" in r["advice"]
    monkeypatch.setattr(
        extra_models,
        "classify",
        lambda name, img: {"label": None, "confidence": 51.0, "top": []},
    )
    assert (
        phone.post("/api/v1/produce-quality", headers=me, files=files).json()["advice"]
        is None
    )  # not sure: no verdict
    from src import inference_service

    monkeypatch.setattr(
        extra_models,
        "classify",
        lambda name, img: {"label": "Potassium", "confidence": 95.0, "top": []},
    )
    n = inference_service.banana_nutrient(leaf_image(1), "en")
    assert n["state"] == "deficiency" and "potash" in n["advice"]
    monkeypatch.setattr(
        extra_models,
        "classify",
        lambda name, img: (_ for _ in ()).throw(RuntimeError("broken")),
    )
    assert (
        inference_service.banana_nutrient(leaf_image(1), "en") is None
    )  # never breaks the scan
