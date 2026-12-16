"""
Train the Random Forest that turns the Pi's sensor readings into a disease risk (src/sensor_risk.py).

    python scripts/train_sensor_risk.py

Needs labelled photos (expert-approved scans, or the field camera's own scans) with 72 h of sensor readings before
each: at least 30 "fungal/bacterial disease" and 30 "healthy". With fewer it says how many more it needs and saves nothing.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src import sensor_risk  # noqa: E402

if __name__ == "__main__":
    result = sensor_risk.train()
    print(json.dumps(result, indent=1))
    if not result["ok"]:
        if result["code"] == "not_enough_data":
            print(f"Not enough data yet: {result['disease']} disease and {result['healthy']} healthy examples "
                  f"with sensor readings; need {result['need_each']} of each. Keep the Pi running and scanning.")
        else:
            print("The sensors do not predict disease better than chance yet; nothing saved.")
    sys.exit(0 if result["ok"] else 1)
