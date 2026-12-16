"""
Disease risk from the Raspberry Pi's sensor readings with a Random Forest (classical machine learning), learned only
from this farm's own data: no public dataset pairs field sensor logs with confirmed diseases.

One example = the 72 hours of readings of a sensor box before a labelled scan (store.labelled_scans):
  1 = a sure diagnosis of a fungal/bacterial disease (the kind wet, humid weather spreads; field_check.spreads_in_water)
  0 = a sure "healthy" answer.  Viruses and mites are left out: humidity does not drive them.
The model is trained only with at least MIN_PER_CLASS examples of each kind, and kept only when 5-fold cross-validation
(folds split by day, so photos of the same day never sit on both sides) beats chance clearly (ROC-AUC >= MIN_CV_AUC).
Until then the app shows how many labelled photos exist; the rule-based alerts keep working meanwhile.

    python scripts/train_sensor_risk.py
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timedelta
from functools import lru_cache

from src import config, store
from src.field_check import spreads_in_water

WINDOW_H = 72
MIN_READINGS = 24  # ~one reading every 3 h at least; fewer cannot describe 3 days of weather
MIN_PER_CLASS = 30
MIN_CV_AUC = 0.65
MODEL = config.MODELS_DIR / "sensor_risk_rf.joblib"
META = config.MODELS_DIR / "sensor_risk.json"
FEATURES = [
    "air_temp_mean", "air_temp_min", "air_temp_max", "humidity_mean", "humid_share",
    "leaf_wet_mean", "leaf_wet_share", "soil_moisture_mean", "leaf_minus_air_mean", "light_mean",
]


def features(rows: list[dict]) -> list[float] | None:
    """Ten numbers describing the readings. A sensor that never reported gives NaN, which the Random Forest
    handles itself. None when there are too few readings."""
    if len(rows) < MIN_READINGS:
        return None

    def col(key):
        return [r["readings"][key] for r in rows if r["readings"].get(key) is not None]

    def mean(v):
        return sum(v) / len(v) if v else math.nan

    def share(v, limit):
        return sum(x >= limit for x in v) / len(v) if v else math.nan

    air, rh, wet = col("air_temp_c"), col("humidity_pct"), col("leaf_wetness_pct")
    leaf_air = [r["readings"]["leaf_temp_c"] - r["readings"]["air_temp_c"] for r in rows
                if r["readings"].get("leaf_temp_c") is not None and r["readings"].get("air_temp_c") is not None]
    return [mean(air), min(air) if air else math.nan, max(air) if air else math.nan, mean(rh),
            share(rh, config.ALERT_BLIGHT_HUMIDITY_PCT), mean(wet), share(wet, config.LEAF_WET_PCT),
            mean(col("soil_moisture_pct")), mean(leaf_air), mean(col("light_lux"))]


def _window(device_id: str, until: datetime) -> list[dict]:
    return store.sensor_history(device_id, (until - timedelta(hours=WINDOW_H)).isoformat(timespec="seconds"),
                                limit=5000, until_iso=until.isoformat(timespec="seconds"))


def _field_user_id() -> int | None:
    found = store.get_user_auth(config.FIELD_CAMERA_USER) if config.FIELD_CAMERA_USER else None
    return found[0]["id"] if found else None


def _label(scan: dict) -> int | None:
    if scan["disease_state"] == "no_disease_detected":
        return 0
    return 1 if spreads_in_water(scan["disease_label"]) else None


def examples() -> tuple[list[list[float]], list[int], list[str]]:
    """(features, labels, day of each example). Every sensor box with enough readings before a scan gives one example.
    shortcut: assumes the server serves one farm (all boxes stand near the scanned plants); pair boxes with plots when there are several farms."""
    devices = [d["device_id"] for d in store.latest_sensor_readings()]
    X, y, days = [], [], []
    for scan in store.labelled_scans(_field_user_id()):
        label = _label(scan)
        if label is None:
            continue
        at = datetime.fromisoformat(scan["received_at"])
        for device in devices:
            f = features(_window(device, at))
            if f is not None:
                X.append(f)
                y.append(label)
                days.append(at.date().isoformat())
    return X, y, days


def train() -> dict:
    X, y, days = examples()
    counts = {"disease": sum(y), "healthy": len(y) - sum(y), "need_each": MIN_PER_CLASS}
    if min(counts["disease"], counts["healthy"]) < MIN_PER_CLASS:
        return {"ok": False, "code": "not_enough_data", **counts}
    import joblib
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import StratifiedGroupKFold, cross_val_score

    rf = RandomForestClassifier(n_estimators=300, min_samples_leaf=3, class_weight="balanced", random_state=0)
    auc = float(cross_val_score(rf, X, y, groups=days, scoring="roc_auc",
                                cv=StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=0)).mean())
    if not auc >= MIN_CV_AUC:  # also catches NaN
        return {"ok": False, "code": "not_better_than_chance", "cv_auc": round(auc, 3), **counts}
    rf.fit(X, y)
    joblib.dump(rf, MODEL)
    meta = {"features": FEATURES, "n_disease": counts["disease"], "n_healthy": counts["healthy"], "cv_auc": round(auc, 3),
            "importance": dict(zip(FEATURES, (round(float(v), 3) for v in rf.feature_importances_))),
            "trained_at": store.now_iso()}
    META.write_text(json.dumps(meta, indent=1), encoding="utf-8")
    _load.cache_clear()
    return {"ok": True, **meta}


@lru_cache(maxsize=1)
def _load(_mtime: float):  # joblib = pickle: safe only because train() above writes this file locally, never a download
    import joblib

    return joblib.load(MODEL), json.loads(META.read_text(encoding="utf-8"))


def device_risks(device_ids: list[str]) -> dict[str, dict]:
    """Per sensor box: {"ok": True, "risk_pct", "cv_auc", "trained_on"} or why there is no ML risk yet."""
    if not device_ids:
        return {}
    if not (MODEL.exists() and META.exists()):
        labels = [_label(s) for s in store.labelled_scans(_field_user_id())]
        learning = {"ok": False, "code": "learning", "disease": labels.count(1), "healthy": labels.count(0),
                    "need_each": MIN_PER_CLASS}
        return {d: learning for d in device_ids}
    rf, meta = _load(MODEL.stat().st_mtime)
    out = {}
    for d in device_ids:
        f = features(_window(d, datetime.now().astimezone()))
        out[d] = ({"ok": False, "code": "not_enough_readings", "need": MIN_READINGS} if f is None else
                  {"ok": True, "risk_pct": round(100 * float(rf.predict_proba([f])[0][1])), "cv_auc": meta["cv_auc"],
                   "trained_on": meta["n_disease"] + meta["n_healthy"]})
    return out
