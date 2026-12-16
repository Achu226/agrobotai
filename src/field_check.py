"""
Field self-check: what the Raspberry Pi should do after its camera photo was checked.

When the AI is unsure, the Pi is asked once for a second photo under its own light. That photo counts only if it is sure
by itself AND names the same condition as the first guess, so a repeat is stricter than any normal single photo. (Averaging
the two would be useless: the average can never be surer than the surer photo.) The result is combined with the leaf wetness and leaf temperature measured at that moment to decide about
watering. The sensors never change the diagnosis itself: no data exists yet to show that they would improve it.
"""
from __future__ import annotations

from src import config

# Diseases that wet leaves do not help to spread; every other supported disease is a fungus or bacterium that they do
_NOT_SPREAD_BY_WATER = ("virus", "mite", "powdery_mildew", "greening", "tungro", "esca")


def spreads_in_water(label: str | None) -> bool:
    return bool(label) and not any(word in label.lower() for word in _NOT_SPREAD_BY_WATER)


def decide(scan: dict, readings: dict, rechecked: bool, first: dict | None = None) -> dict:
    """`scan`: store.get_scan() of the newest photo. `first`: the unsure scan it repeats (None when that photo was refused).
    `readings`: the Pi's sensor values at that moment."""
    disease = (scan.get("result") or {}).get("disease") or {}
    unsure = scan["summary_state"] == "uncertain"
    wet, leaf, air = (readings.get(k) for k in ("leaf_wetness_pct", "leaf_temp_c", "air_temp_c"))
    out = {"next": "done", "rechecked": rechecked, "ask_expert": unsure and rechecked, "watering": "normal",
           "reason": None, "readings": readings}
    if unsure and not rechecked:
        return out | {"next": "recheck"}
    guess = (((first or {}).get("result") or {}).get("disease") or {}).get("label")
    if not unsure and guess and disease.get("label") and disease["label"] != guess:
        return out | {"ask_expert": True, "reason": "photos_disagree"}
    if disease.get("state") == "disease_detected" and spreads_in_water(disease.get("label")) \
            and wet is not None and wet >= config.LEAF_WET_PCT:
        # A leaf clearly hotter than the air has stopped cooling itself: the plant is thirsty, so it still gets water
        if leaf is not None and air is not None and leaf - air >= config.LEAF_STRESS_C:
            return out | {"reason": "plant_thirsty"}
        return out | {"watering": "hold", "reason": "wet_leaves", "hold_hours": config.FIELD_HOLD_HOURS}
    return out
