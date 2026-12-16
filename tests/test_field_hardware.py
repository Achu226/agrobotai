"""Automatic watering, leaf wetness and the field camera (iot/raspberry_pi + /api/v1/sensors/photo)."""
import importlib.util
import json
import sys
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests.conftest import install_model, FixedLogitNet, jpeg_bytes, leaf_image, logits_for
from src import api_v1, config, field_check, store
from tests.test_api_v1 import _install_both, _register, phone  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("agent", ROOT / "iot/raspberry_pi/agrobot_sensor_agent.py")
agent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent)

NOW = 1_800_000_000.0
PUMP = {"start_below_pct": 30, "min_gap_minutes": 60, "max_runs_per_day": 4}


@pytest.mark.parametrize("readings, runs, tank, why", [
    ({"soil_moisture_pct": 20}, [], False, ""),
    ({"soil_moisture_pct": 20, "tank_ok": 1}, [NOW - 7200], True, ""),
    ({"air_temp_c": 40}, [], False, "no live soil moisture"),
    ({"soil_moisture_pct": 30}, [], False, "moist enough"),
    ({"soil_moisture_pct": 20, "tank_ok": 0}, [], True, "tank"),
    ({"soil_moisture_pct": 20}, [], True, "tank"),  # switch could not be read
    ({"soil_moisture_pct": 20}, [NOW - 600], False, "soak"),
    ({"soil_moisture_pct": 20}, [NOW + 9999], False, "soak"),  # the Pi's clock jumped back
    ({"soil_moisture_pct": 0}, [NOW - h * 3600 for h in (2, 5, 9, 20)], False, "daily limit"),  # sensor out of the soil
])
def test_pump_runs_only_when_every_check_passes(readings, runs, tank, why):
    got = agent.pump_blocked(readings, PUMP, runs, NOW, tank)
    assert (got == "") if why == "" else (why in got)


@pytest.fixture()
def relay(monkeypatch, tmp_path):
    events = []

    class Relay:
        def __init__(self, pin, active_high, initial_value):
            events.append(("init", initial_value))

        on = lambda self: events.append("on")
        off = lambda self: events.append("off")
        close = lambda self: events.append("close")

    monkeypatch.setitem(sys.modules, "gpiozero", types.SimpleNamespace(OutputDevice=Relay))
    monkeypatch.setattr(agent, "PUMP_LOG_PATH", tmp_path / "pump_runs.json")
    return events


def test_pump_is_switched_off_when_the_agent_is_stopped_while_pumping(relay, monkeypatch):
    def stopped(_):
        raise SystemExit

    monkeypatch.setattr(agent.time, "sleep", stopped)
    with pytest.raises(SystemExit):
        agent.water_if_dry({"soil_moisture_pct": 5}, {"pump": PUMP}, NOW)
    assert relay == [("init", False), "on", "off", "close"]
    assert "soak" in agent.water_if_dry({"soil_moisture_pct": 5}, {"pump": PUMP}, NOW + 60)  # the cut-short run counted


def test_pump_time_is_capped_and_a_broken_log_keeps_it_off(relay, monkeypatch):
    slept = []
    monkeypatch.setattr(agent.time, "sleep", slept.append)
    agent.water_if_dry({"soil_moisture_pct": 5}, {"pump": PUMP | {"run_seconds": 99999}}, NOW)
    assert slept == [agent.PUMP_MAX_SECONDS]
    relay.clear()
    agent.PUMP_LOG_PATH.write_text("{broken")
    with pytest.raises(ValueError):
        agent.water_if_dry({"soil_moisture_pct": 5}, {"pump": PUMP}, NOW)
    assert relay == []


def test_photos_only_in_daylight_and_not_too_often():
    noon, night = datetime(2026, 12, 12, 12), datetime(2026, 12, 12, 21)
    assert agent.photo_due({}, None, noon) and not agent.photo_due({}, None, night)
    assert not agent.photo_due({"every_minutes": 120}, noon - timedelta(minutes=30), noon)
    assert agent.photo_due({"every_minutes": 120}, noon - timedelta(minutes=120), noon)


def test_example_config_keeps_new_hardware_off():
    cfg = json.loads((ROOT / "iot/raspberry_pi/config.example.json").read_text())
    assert not any(x["enabled"] for x in (cfg["pump"], cfg["camera"], cfg["sensors"]["leaf_wetness"], cfg["sensors"]["water_tank"]))
    assert set(cfg["sensors"]) <= set(agent.SENSORS)


def _wet(hours_ago, pct):
    at = datetime.now(timezone.utc) - timedelta(hours=hours_ago)
    return {"received_at": at.isoformat(), "readings": {"leaf_wetness_pct": pct}}


def test_leaf_wet_hours_stop_at_a_dry_reading_or_a_gap():
    steps = [x / 2 for x in range(24, -1, -1)]  # 12 h ago ... now, every 30 min
    assert api_v1.leaf_wet_hours([_wet(h, 90) for h in steps]) == pytest.approx(12, abs=0.01)
    assert api_v1.leaf_wet_hours([_wet(h, 10 if h == 3 else 90) for h in steps]) == pytest.approx(2.5, abs=0.01)
    assert api_v1.leaf_wet_hours([_wet(h, 90) for h in steps if not 4 <= h <= 6]) == pytest.approx(3.5, abs=0.01)
    assert api_v1.leaf_wet_hours([_wet(0, 10)]) == 0 and api_v1.leaf_wet_hours([]) == 0


def test_wet_leaves_and_empty_tank_reach_the_phone(phone, monkeypatch):  # noqa: F811
    monkeypatch.setattr(config, "SENSOR_INGEST_TOKEN", "tok")
    headers, _ = _register(phone)
    res = phone.post("/api/v1/sensors/readings", headers={"X-Sensor-Token": "tok"},
                     json={"device_id": "pi-1", "readings": {"leaf_wetness_pct": 90, "tank_ok": 0}})
    assert res.status_code == 201
    monkeypatch.setattr(store, "sensor_history", lambda *_: [_wet(h / 2, 90) for h in range(22, -1, -1)])
    alerts = phone.get("/api/v1/alerts", headers=headers).json()["alerts"]
    assert [(a["code"], a["value"]) for a in alerts] == [("tank_empty", 0), ("leaf_wet", 11)]


def test_field_camera_photo_becomes_the_owners_scan(phone, monkeypatch):  # noqa: F811
    _install_both()
    headers, _ = _register(phone, "farmer1")
    other, _ = _register(phone, "farmer2")

    def send(token="tok"):
        return phone.post("/api/v1/sensors/photo", headers={"X-Sensor-Token": token}, data={"plot": "North"},
                          files={"file": ("f.jpg", jpeg_bytes(leaf_image()), "image/jpeg")})

    assert send().status_code == 503  # no sensor token configured
    monkeypatch.setattr(config, "SENSOR_INGEST_TOKEN", "tok")
    assert send("wrong").status_code == 401
    assert send().status_code == 503  # no owner configured
    monkeypatch.setattr(config, "FIELD_CAMERA_USER", "farmer1")
    res = send()
    assert res.status_code == 200, res.text
    assert [s["plot"] for s in phone.get("/api/v1/scans", headers=headers).json()["scans"]] == ["North"]
    assert phone.get("/api/v1/scans", headers=other).json()["scans"] == []


def test_agent_builds_a_photo_upload_the_server_accepts(phone, monkeypatch):  # noqa: F811
    _install_both()
    headers, _ = _register(phone, "farmer1")
    monkeypatch.setattr(config, "SENSOR_INGEST_TOKEN", "tok")
    monkeypatch.setattr(config, "FIELD_CAMERA_USER", "farmer1")

    class Res:
        def __init__(self, r):
            self.r = r

        __enter__ = lambda self: self
        __exit__ = lambda self, *_: None
        read = lambda self: self.r.content

    def urlopen(req, timeout):
        return Res(phone.post("/api/v1/sensors/photo", content=req.data, headers=dict(req.header_items())))

    monkeypatch.setattr(agent.urllib.request, "urlopen", urlopen)
    out = agent.send_photo("http://pi", "tok", {"plot": "வடக்கு"}, jpeg_bytes(leaf_image()))
    assert out["scan"]["plot"] == "வடக்கு"


@pytest.mark.parametrize("readings, runs, tank, why", [
    ({}, [NOW - 60], False, ""),  # a person decided: no soil or waiting-time check
    ({"tank_ok": 0}, [], True, "tank"),
    ({}, [NOW - h * 3600 for h in (1, 2, 3, 4)], False, "daily limit"),
])
def test_water_now_still_obeys_tank_and_daily_limit(readings, runs, tank, why):
    got = agent.pump_blocked(readings, PUMP, runs, NOW, tank, manual=True)
    assert (got == "") if why == "" else (why in got)


def test_water_now_does_nothing_when_the_pump_is_not_enabled(relay):
    assert "not enabled" in agent.water_on_request({"pump": {"enabled": False}})
    assert relay == []


def test_agent_obeys_a_button_and_survives_an_old_server(monkeypatch):
    clock, done = [0.0], []
    monkeypatch.setattr(agent.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(agent.time, "sleep", lambda s: clock.__setitem__(0, clock[0] + s))
    monkeypatch.setattr(agent, "water_on_request", lambda cfg: done.append("water") or "ran")
    monkeypatch.setattr(agent, "send_field_photo", lambda *a: done.append("photo"))
    answers = iter([OSError("404"), [], ["water", "photo"]])

    def fetch(*_):
        got = next(answers)
        if isinstance(got, Exception):
            raise got
        return got

    monkeypatch.setattr(agent, "fetch_commands", fetch)
    agent.wait_and_obey(60, "http://x", "tok", "pi-1", {"pump": {"enabled": True}, "camera": {"enabled": True}}, 8000)
    assert done == ["water", "photo"] and clock[0] == 15  # back early, so the phone sees the result at once
    agent.wait_and_obey(60, "http://x", "tok", "pi-1", {}, 8000)  # nothing to control: plain wait, no requests
    assert clock[0] == 75


def test_button_press_reaches_the_pi_once_and_only_from_the_owner(phone, monkeypatch):  # noqa: F811
    monkeypatch.setattr(config, "SENSOR_INGEST_TOKEN", "tok")
    monkeypatch.setattr(config, "FIELD_CAMERA_USER", "Farmer1")
    api_v1._field_commands.clear()
    owner, _ = _register(phone, "farmer1")
    other, _ = _register(phone, "farmer2")
    pi = {"X-Sensor-Token": "tok"}

    def press(headers, action="water", device="pi-1"):
        return phone.post("/api/v1/sensors/command", headers=headers, json={"device_id": device, "action": action}).status_code

    def fetch(headers=pi):
        return phone.get("/api/v1/sensors/commands?device_id=pi-1", headers=headers)

    assert press(owner) == 409  # no such device yet
    phone.post("/api/v1/sensors/readings", headers=pi, json={"device_id": "pi-1", "readings": {"light_lux": 42000, "camera_on": 1}})
    assert press(other) == 403 and press({}) == 401 and press(owner, "explode") == 422
    assert fetch({"X-Sensor-Token": "bad"}).status_code == 401
    assert fetch().json() == {"actions": []}
    assert press(owner) == 200 and press(owner, "photo") == 200
    assert fetch().json() == {"actions": ["water", "photo"]} and fetch().json() == {"actions": []}
    assert press(owner) == 200
    monkeypatch.setattr(api_v1, "FIELD_COMMAND_SECONDS", -1)
    assert press(owner) == 200 and fetch().json() == {"actions": []}  # an old press never starts the pump
    assert phone.get("/api/v1/sensors/status", headers=owner).json()["can_control"] is True
    assert phone.get("/api/v1/sensors/status", headers=other).json()["can_control"] is False


def test_only_the_owner_sees_the_last_field_photo(phone, monkeypatch):  # noqa: F811
    _install_both()
    owner, _ = _register(phone, "farmer1")
    other, _ = _register(phone, "farmer2")
    monkeypatch.setattr(config, "SENSOR_INGEST_TOKEN", "tok")
    monkeypatch.setattr(config, "FIELD_CAMERA_USER", "farmer1")

    def last(headers):
        return phone.get("/api/v1/sensors/status", headers=headers).json()["field_photo"]

    assert last(owner) is None
    res = phone.post("/api/v1/sensors/photo", headers={"X-Sensor-Token": "tok"}, files={"file": ("f.jpg", jpeg_bytes(leaf_image()), "image/jpeg")})
    assert last(owner)["id"] == res.json()["scan"]["id"] and last(other) is None


@pytest.mark.parametrize("milliamps, watts", [(-800, 10.4), (500, -6.5)])  # sun charging it / Pi draining it
def test_battery_power_is_positive_while_the_sun_charges_it(monkeypatch, milliamps, watts):
    ina = types.SimpleNamespace(bus_voltage=13.0, current=milliamps)
    monkeypatch.setitem(sys.modules, "board", types.SimpleNamespace(I2C=lambda: None))
    monkeypatch.setitem(sys.modules, "adafruit_ina219", types.SimpleNamespace(INA219=lambda bus, addr: ina))
    got = agent.read_battery_ina219({})
    assert got == {"battery_v": 13.0, "battery_w": watts}
    for key, value in got.items():
        lo, hi = api_v1.SENSOR_RANGES[key]
        assert lo <= value <= hi


def test_new_sensors_read_and_refuse_impossible_values(monkeypatch):
    monkeypatch.setitem(sys.modules, "board", types.SimpleNamespace(I2C=lambda: None))
    sht = types.SimpleNamespace(temperature=31.26, relative_humidity=64.04)
    monkeypatch.setitem(sys.modules, "adafruit_sht31d", types.SimpleNamespace(SHT31D=lambda bus, address: sht))
    leaf = types.SimpleNamespace(object_temperature=29.97)
    monkeypatch.setitem(sys.modules, "adafruit_mlx90614", types.SimpleNamespace(MLX90614=lambda bus, address: leaf))
    both = {"sensors": {"sht31": {"enabled": True}, "mlx90614": {"enabled": True}}}
    assert agent.read_all(both) == ({"air_temp_c": 31.3, "humidity_pct": 64.0, "leaf_temp_c": 30.0}, {})
    leaf.object_temperature = 1037.5  # the chip's error bit
    readings, errors = agent.read_all(both)
    assert "leaf_temp_c" not in readings and "impossible" in errors["mlx90614"]


def _scan(state="disease_detected", label="Tomato_Late_blight"):
    summary = {"uncertain": "uncertain", "disease_detected": "disease_detected"}.get(state, "no_supported_condition_detected")
    return {"summary_state": summary, "result": {"disease": {"state": state, "label": label}}}


WET = {"leaf_wetness_pct": 80, "leaf_temp_c": 25, "air_temp_c": 26}


@pytest.mark.parametrize("scan, readings, rechecked, want", [
    (_scan("uncertain"), WET, False, ("recheck", "normal", None, False)),
    (_scan("uncertain"), WET, True, ("done", "normal", None, True)),
    (_scan(), WET, False, ("done", "hold", "wet_leaves", False)),
    (_scan(), WET | {"leaf_temp_c": 28}, False, ("done", "normal", "plant_thirsty", False)),
    (_scan(), {"leaf_wetness_pct": 80}, False, ("done", "hold", "wet_leaves", False)),  # no leaf thermometer
    (_scan(), {"leaf_wetness_pct": 10}, False, ("done", "normal", None, False)),
    (_scan(), {}, False, ("done", "normal", None, False)),  # wetness unknown: never a pause
    (_scan(label="Tomato__Tomato_mosaic_virus"), WET, False, ("done", "normal", None, False)),
    (_scan("no_disease_detected", None), WET, False, ("done", "normal", None, False)),
])
def test_field_decision(scan, readings, rechecked, want):
    got = field_check.decide(scan, readings, rechecked)
    assert (got["next"], got["watering"], got["reason"], got["ask_expert"]) == want


@pytest.mark.parametrize("moisture, manual, why", [(20, False, "paused"), (10, False, ""), (20, True, "")])
def test_pause_ends_for_very_dry_soil_and_a_person(moisture, manual, why):
    got = agent.pump_blocked({"soil_moisture_pct": moisture}, PUMP, [], NOW, False, manual, hold_until=NOW + 60)
    assert (got == "") if why == "" else (why in got)
    assert agent.pump_blocked({"soil_moisture_pct": moisture}, PUMP, [], NOW + 61, False, manual, hold_until=NOW + 60) == ""


@pytest.fixture()
def field(phone, monkeypatch, relay):  # noqa: F811
    """The real agent code talking to the real server; only the camera, light and sensors are pretend."""
    _install_both()
    headers, _ = _register(phone, "farmer1")
    monkeypatch.setattr(config, "SENSOR_INGEST_TOKEN", "tok")
    monkeypatch.setattr(config, "FIELD_CAMERA_USER", "farmer1")
    monkeypatch.setattr(agent, "read_all", lambda cfg: (dict(WET), {}))
    sent = []

    class Res:
        def __init__(self, r):
            self.r = r

        __enter__ = lambda self: self
        __exit__ = lambda self, *_: None
        read = lambda self: self.r.content

    def urlopen(req, timeout):
        res = phone.post("/api/v1/sensors/photo", content=req.data, headers=dict(req.header_items()))
        sent.append(res)
        if res.status_code >= 400:
            raise agent.urllib.error.HTTPError(req.full_url, res.status_code, "refused", {}, None)
        return Res(res)

    monkeypatch.setattr(agent.urllib.request, "urlopen", urlopen)
    return types.SimpleNamespace(headers=headers, sent=sent, relay=relay, phone=phone,
                                 config={"camera": {"enabled": True, "self_check": True}})


def test_sure_answer_needs_one_photo_and_pauses_watering(field, monkeypatch):
    monkeypatch.setattr(agent, "take_photo", lambda: jpeg_bytes(leaf_image()))
    agent.check_plant("http://pi", "tok", field.config)
    assert len(field.sent) == 1 and field.relay == []
    hours = (field.config["watering_hold_until"] - agent.time.time()) / 3600
    assert hours == pytest.approx(config.FIELD_HOLD_HOURS, abs=0.01)
    photo = field.phone.get("/api/v1/sensors/status", headers=field.headers).json()["field_photo"]
    assert photo["check"]["reason"] == "wet_leaves" and photo["check"]["readings"] == WET


def test_unsure_ai_gets_a_second_photo_under_the_light(field, monkeypatch):
    install_model("disease", FixedLogitNet(logits_for(len(config.DISEASE_CLASSES), None)))  # never sure
    lit = []
    monkeypatch.setattr(agent, "take_photo", lambda: lit.append(field.relay[-1:] == ["on"]) or jpeg_bytes(leaf_image(len(lit))))
    field.config["watering_hold_until"] = 9e12  # an old pause
    answer = agent.check_plant("http://pi", "tok", field.config)
    assert lit == [False, True] and field.relay == [("init", False), "on", "off", "close"]
    first, second = (r.json() for r in field.sent)
    assert first["check"]["next"] == "recheck" and answer == second
    assert second["check"]["ask_expert"] and second["check"]["first"]["scan_id"] == first["scan"]["id"]
    assert field.config["watering_hold_until"] == 0
    assert len(field.phone.get("/api/v1/scans", headers=field.headers).json()["scans"]) == 2


@pytest.mark.parametrize("second, ask, reason", [
    ("Tomato_Early_blight", False, "wet_leaves"), ("Tomato_Late_blight", True, "photos_disagree")])
def test_a_sure_second_photo_must_agree_with_the_first_guess(field, monkeypatch, second, ask, reason):
    index = {name: i for i, name in config.DISEASE_CLASSES.items()}
    n = len(config.DISEASE_CLASSES)
    shots = iter([("Tomato_Early_blight", 3.0), (second, 12.0)])  # unsure, then sure

    def shoot():
        label, strength = next(shots)
        install_model("disease", FixedLogitNet(logits_for(n, index[label], strength)))
        return jpeg_bytes(leaf_image())

    monkeypatch.setattr(agent, "take_photo", shoot)
    check = agent.check_plant("http://pi", "tok", field.config)["check"]
    assert len(field.sent) == 2 and (check["ask_expert"], check["reason"]) == (ask, reason)
    assert bool(field.config["watering_hold_until"]) is not ask


def test_dark_photo_is_retaken_with_the_light_only_when_enabled(field, monkeypatch):
    shots = iter([leaf_image() // 20, leaf_image()] * 2)
    monkeypatch.setattr(agent, "take_photo", lambda: jpeg_bytes(next(shots)))
    answer = agent.check_plant("http://pi", "tok", field.config)
    assert [r.status_code for r in field.sent] == [422, 200]
    assert answer["check"]["rechecked"] and answer["scan"]["disease_state"] == "disease_detected"
    with pytest.raises(agent.urllib.error.HTTPError):
        agent.check_plant("http://pi", "tok", {"camera": {"enabled": True}})


def test_field_photo_refuses_bad_readings_and_foreign_first_scans(phone, monkeypatch):  # noqa: F811
    _install_both()
    _register(phone, "farmer1")
    other, _ = _register(phone, "farmer2")
    monkeypatch.setattr(config, "SENSOR_INGEST_TOKEN", "tok")
    monkeypatch.setattr(config, "FIELD_CAMERA_USER", "farmer1")
    photo = {"file": ("f.jpg", jpeg_bytes(leaf_image()), "image/jpeg")}
    foreign = phone.post("/api/v1/analyze", headers=other, files=photo, data={"include_advice": "false"}).json()["scan"]["id"]

    def send(**data):
        return phone.post("/api/v1/sensors/photo", headers={"X-Sensor-Token": "tok"}, files=photo, data=data).status_code

    assert send(readings="{broken") == 422 and send(readings='{"leaf_temp_c": 900}') == 422 and send(readings="[1]") == 422
    assert send(rechecked="true", first_scan_id=foreign) == 404 and send(first_scan_id=99999) == 404


def test_one_sensor_can_be_tested_before_it_is_enabled(monkeypatch, tmp_path, capsys):
    cfg = json.loads((ROOT / "iot/raspberry_pi/config.my_kit.json").read_text())
    cfg["sensors"]["bh1750"]["enabled"] = False
    path = tmp_path / "config.json"
    path.write_text(json.dumps(cfg))
    seen = []
    monkeypatch.setattr(agent, "CONFIG_PATH", path)
    monkeypatch.setattr(agent, "SENSORS", {k: (lambda c, k=k: seen.append(k) or {"light_lux": 5}) for k in agent.SENSORS})
    monkeypatch.setattr(sys, "argv", ["agent", "--test", "bh1750"])
    assert agent.main() == 0 and seen == ["bh1750"]
    assert json.loads(capsys.readouterr().out)["readings"] == {"light_lux": 5}
    monkeypatch.setattr(sys, "argv", ["agent", "--test", "typo"])
    with pytest.raises(SystemExit):
        agent.main()


def test_my_kit_settings_match_the_example_and_keep_pump_and_battery_off():
    example, kit = (json.loads((ROOT / f"iot/raspberry_pi/config.{n}.json").read_text()) for n in ("example", "my_kit"))
    for s in kit["sensors"]:
        assert {**kit["sensors"][s], "enabled": 0} == {**example["sensors"][s], "enabled": 0}
    assert {k: v for k, v in kit.items() if k != "sensors"} == {k: v for k, v in example.items() if k != "sensors"}
    assert not kit["pump"]["enabled"] and not kit["camera"]["enabled"] and not kit["sensors"]["battery_ina219"]["enabled"]
