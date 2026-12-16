from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

import server
from src import farm_records, market_prices, weather_forecast
from tests.conftest import LAN_PHONE, jpeg_bytes, leaf_image
from tests.test_api_v1 import _admin_headers, _register


@pytest.fixture()
def phone(monkeypatch):
    # No internet in tests: weather unavailable, no data.gov.in key
    monkeypatch.setattr(
        weather_forecast.WeatherService,
        "get_weather_data",
        lambda self, location: {
            "ok": False,
            "code": "weather_unavailable",
            "error": "offline",
        },
    )
    monkeypatch.setattr(
        market_prices,
        "prices",
        lambda c, s: {"ok": False, "code": "not_configured", "error": "no key"},
    )
    return TestClient(server.app, client=LAN_PHONE)


def test_quantity_units_and_seasons():
    assert (
        farm_records.to_kg("350 kg") == 350 and farm_records.to_kg("4 quintal") == 400
    )
    assert (
        farm_records.to_kg("1.5 ton") == 1500 and farm_records.to_kg("250 கிலோ") == 250
    )
    assert farm_records.to_kg("2 bags") is None and farm_records.to_kg(None) is None
    assert (
        farm_records.season_of("2026-11-20") == "Rabi 2026-27"
        and farm_records.season_of("2026-05-02") == "Summer 2026"
    )


def test_yield_per_acre_and_profit_per_kg(phone):
    me, _ = _register(phone, username="yield_me", location="Salem")
    day = "2026-08-10"
    for e in (
        {"kind": "sowing", "product": "tomato", "cost": 2000},
        {"kind": "harvest", "product": "tomato", "quantity": "8 quintal"},
        {
            "kind": "harvest",
            "quantity": "3 bags",
        },  # unknown unit: counted as unclear, not guessed
        {"kind": "sale", "product": "tomato", "quantity": "800 kg", "cost": 18000},
    ):
        assert (
            phone.post(
                "/api/v1/diary", headers=me, json={"plot": "North", "done_on": day, **e}
            ).status_code
            == 201
        )
    assert (
        phone.put(
            "/api/v1/plots/area", headers=me, json={"plot": "north", "acres": 2}
        ).status_code
        == 200
    )
    row = phone.get("/api/v1/yield", headers=me).json()["rows"][0]
    assert row["season"] == "Kharif 2026" and row["crop"] == "Tomato"
    assert (
        row["harvest_kg"] == 800
        and row["kg_per_acre"] == 400
        and row["unclear_entries"] == 1
    )
    assert row["profit"] == 16000 and row["profit_per_kg"] == 20


def test_village_price_needs_two_farmers_and_triggers_sell_alert(phone):
    me, _ = _register(phone, username="price_me", location="Salem")
    n1, _ = _register(phone, username="price_n1", location="Salem")
    n2, _ = _register(phone, username="price_n2", location="Salem")
    far, _ = _register(phone, username="price_far", location="Madurai")
    day = (date.today() - timedelta(days=1)).isoformat()
    sale = {"plot": "P", "kind": "sale", "product": "Tomato", "done_on": day}
    phone.post(
        "/api/v1/diary", headers=n1, json=sale | {"quantity": "100 kg", "cost": 3000}
    )
    phone.put(
        "/api/v1/prices/target", headers=me, json={"crop": "tomato", "rs_per_kg": 30}
    )
    trend = phone.get("/api/v1/prices/trend?crop=Tomato", headers=me).json()
    assert (
        trend["village"] == [] and trend["latest"] is None
    )  # one farmer's price is never shown
    phone.post(
        "/api/v1/diary", headers=n2, json=sale | {"quantity": "1 quintal", "cost": 3600}
    )
    phone.post(
        "/api/v1/diary", headers=far, json=sale | {"quantity": "100 kg", "cost": 9900}
    )  # other village
    trend = phone.get("/api/v1/prices/trend?crop=tomato", headers=me).json()
    assert (
        trend["village"][0]["rs_per_kg"] == 33 and trend["village"][0]["farmers"] == 2
    )
    assert trend["latest"]["source"] == "village" and trend["sell_now"] is True
    alert = [
        a
        for a in phone.get("/api/v1/alerts", headers=me).json()["alerts"]
        if a["code"] == "price_target"
    ]
    assert alert == [
        {
            "code": "price_target",
            "device": "price-Tomato",
            "crop": "Tomato",
            "value": 33.0,
            "threshold": 30.0,
            "source": "village",
        }
    ]
    phone.put(
        "/api/v1/prices/target", headers=me, json={"crop": "Tomato", "rs_per_kg": None}
    )
    assert phone.get("/api/v1/prices/targets", headers=me).json()["targets"] == {}


def test_briefing_in_tamil_mentions_todays_task(phone):
    me, _ = _register(phone, username="brief_me", location="Salem")
    today = date.today().isoformat()
    phone.post(
        "/api/v1/diary",
        headers=me,
        json={
            "plot": "North",
            "kind": "irrigation",
            "done_on": today,
            "remind_on": today,
        },
    )
    ta = phone.get("/api/v1/briefing?language=ta", headers=me).json()
    assert (
        ta["language"] == "ta"
        and "வணக்கம்" in ta["text"]
        and "நீர் பாசனம் (North)" in ta["text"]
    )
    en = phone.get("/api/v1/briefing?language=en", headers=me).json()["text"]
    assert "1 task(s) today: irrigation (North)" in en
    assert phone.get("/api/v1/briefing").status_code == 401


def test_village_board_is_per_village_with_photos_replies_and_moderation(phone):
    me, _ = _register(phone, username="board_me", location="Salem")
    friend, _ = _register(phone, username="board_friend", location="salem")
    stranger, _ = _register(phone, username="board_far", location="Madurai")
    nowhere, _ = _register(phone, username="board_none", location="")
    post = phone.post(
        "/api/v1/community",
        headers=me,
        data={"text": "Leaf curl on my chilli?"},
        files={"file": ("leaf.jpg", jpeg_bytes(leaf_image()), "image/jpeg")},
    )
    assert post.status_code == 201 and post.json()["post"]["has_photo"] is True
    pid = post.json()["post"]["id"]
    assert (
        phone.post(
            "/api/v1/community",
            headers=friend,
            data={"text": "Spray neem oil", "reply_to": pid},
        ).status_code
        == 201
    )
    assert (
        phone.post(
            "/api/v1/community", headers=stranger, data={"text": "hi", "reply_to": pid}
        ).status_code
        == 404
    )
    assert (
        phone.post(
            "/api/v1/community", headers=nowhere, data={"text": "hi"}
        ).status_code
        == 409
    )
    assert (
        phone.post(
            "/api/v1/community",
            headers=me,
            data={"text": "x"},
            files={"file": ("a.jpg", b"not an image", "image/jpeg")},
        ).status_code
        == 400
    )
    assert [
        p["text"]
        for p in phone.get("/api/v1/community", headers=friend).json()["posts"]
    ] == ["Spray neem oil", "Leaf curl on my chilli?"]
    assert phone.get("/api/v1/community", headers=stranger).json()["posts"] == []
    assert (
        phone.get(f"/api/v1/community/{pid}/photo", headers=friend).headers[
            "content-type"
        ]
        == "image/jpeg"
    )
    assert (
        phone.get(f"/api/v1/community/{pid}/photo", headers=stranger).status_code == 404
    )
    assert phone.delete(f"/api/v1/community/{pid}", headers=friend).status_code == 403
    admin = _admin_headers(phone)
    assert (
        phone.post(
            f"/api/v1/admin/community/{pid}/hide", headers=me, json={"hidden": True}
        ).status_code
        == 403
    )
    assert (
        phone.post(
            f"/api/v1/admin/community/{pid}/hide", headers=admin, json={"hidden": True}
        ).status_code
        == 200
    )
    assert [
        p["text"]
        for p in phone.get("/api/v1/community", headers=friend).json()["posts"]
    ] == ["Spray neem oil"]
    assert any(
        p["hidden"]
        for p in phone.get("/api/v1/admin/community", headers=admin).json()["posts"]
    )
    assert phone.delete(f"/api/v1/community/{pid}", headers=admin).json() == {
        "deleted": pid
    }
    assert (
        phone.get("/api/v1/community", headers=me).json()["posts"] == []
    )  # the reply went with it


def test_author_can_delete_own_post_after_admin_hid_it(phone):
    me, _ = _register(phone, username="hide_me", location="Erode")
    friend, _ = _register(phone, username="hide_friend", location="Erode")
    pid = phone.post("/api/v1/community", headers=me, data={"text": "Wilt in banana"}).json()["post"]["id"]
    admin = _admin_headers(phone)
    assert phone.post(f"/api/v1/admin/community/{pid}/hide", headers=admin, json={"hidden": True}).status_code == 200
    assert phone.delete(f"/api/v1/community/{pid}", headers=friend).status_code == 404  # hidden: not visible to others
    assert phone.delete(f"/api/v1/community/{pid}", headers=me).json() == {"deleted": pid}
    assert phone.delete(f"/api/v1/community/{pid}", headers=me).status_code == 404
