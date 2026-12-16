import json
from datetime import datetime, timedelta, timezone

from src import sensor_risk, store


def _seed(n_each: int, signal: bool = True):
    """n_each disease + n_each healthy expert-approved scans, one per day, each after 30 hourly readings.
    With `signal`, disease days were humid and wet; without, every day looks the same."""
    store.migrate()
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    with store.connect() as conn:
        for i in range(2 * n_each):
            sick = i % 2 == 0
            at = start + timedelta(days=i)
            for h in range(30, 0, -1):
                wet = sick and signal
                readings = {"air_temp_c": 22 + (h % 5), "humidity_pct": 95 if wet else 60,
                            "leaf_wetness_pct": 80 if wet else 10, "soil_moisture_pct": 40}
                conn.execute("INSERT INTO sensor_readings (device_id, received_at, readings_json) VALUES ('pi', ?, ?)",
                             ((at - timedelta(hours=h)).isoformat(timespec="seconds"), json.dumps(readings)))
            conn.execute(
                """INSERT INTO scans (uuid, received_at, inference_status, disease_label, disease_state, review_status)
                   VALUES (?, ?, 'succeeded', ?, ?, 'approved')""",
                (f"u{i}", at.isoformat(timespec="seconds"), "Tomato_Late_blight" if sick else "Tomato_healthy",
                 "disease_detected" if sick else "no_disease_detected"))


def _use_tmp_model(tmp_path, monkeypatch):
    monkeypatch.setattr(sensor_risk, "MODEL", tmp_path / "rf.joblib")
    monkeypatch.setattr(sensor_risk, "META", tmp_path / "rf.json")


def test_too_few_readings_give_no_features():
    assert sensor_risk.features([{"readings": {"humidity_pct": 90}}] * (sensor_risk.MIN_READINGS - 1)) is None
    f = sensor_risk.features([{"readings": {"humidity_pct": 95}}] * sensor_risk.MIN_READINGS)
    assert len(f) == len(sensor_risk.FEATURES) and f[3] == 95 and f[4] == 1.0


def test_refuses_to_train_on_too_little_data(tmp_path, monkeypatch):
    _use_tmp_model(tmp_path, monkeypatch)
    _seed(5)
    out = sensor_risk.train()
    assert out == {"ok": False, "code": "not_enough_data", "disease": 5, "healthy": 5, "need_each": 30}
    assert not sensor_risk.MODEL.exists()
    assert sensor_risk.device_risks(["pi"])["pi"]["code"] == "learning"


def test_refuses_sensors_that_do_not_predict(tmp_path, monkeypatch):
    _use_tmp_model(tmp_path, monkeypatch)
    _seed(30, signal=False)
    out = sensor_risk.train()
    assert out["ok"] is False and out["code"] == "not_better_than_chance"
    assert not sensor_risk.MODEL.exists()


def test_learns_humid_weather_and_scores_now(tmp_path, monkeypatch):
    _use_tmp_model(tmp_path, monkeypatch)
    _seed(30)
    out = sensor_risk.train()
    assert out["ok"] is True and out["cv_auc"] >= 0.9 and out["n_disease"] == out["n_healthy"] == 30
    # the last 72 h of the box are old seed data -> not enough readings now
    assert sensor_risk.device_risks(["pi"])["pi"]["code"] == "not_enough_readings"
    now = datetime.now(timezone.utc)
    with store.connect() as conn:
        for h in range(30, 0, -1):
            conn.execute("INSERT INTO sensor_readings (device_id, received_at, readings_json) VALUES ('pi', ?, ?)",
                         ((now - timedelta(hours=h)).isoformat(timespec="seconds"),
                          json.dumps({"air_temp_c": 23, "humidity_pct": 95, "leaf_wetness_pct": 80, "soil_moisture_pct": 40})))
    risk = sensor_risk.device_risks(["pi"])["pi"]
    assert risk["ok"] is True and risk["risk_pct"] >= 80 and risk["trained_on"] == 60
