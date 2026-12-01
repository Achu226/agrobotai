"""
After train_models.train_model: get the small task models (src/extra_models.py) ready to serve, or reject them.

    python scripts/finish_task_models.py [produce banana_nutrient]

For each model: test accuracy (overall and per class) on the held-out test split it never trained on, a temperature
fitted on the validation split (models/calibration.json under its name), models/<name>_classes.json, and an ONNX copy
for the Pi (models/onnx/<name>_model.onnx + .json). A model below MIN_ACCURACY is not made servable (no classes file).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.calibrate_models import ece, fit_temperature  # noqa: E402
from scripts.compare_disease_models import load  # noqa: E402
from scripts.train_field_model import EVAL_TF, Images, files  # noqa: E402

DATA = {"produce": "produce_quality", "banana_nutrient": "banana_nutrient"}
MIN_ACCURACY = 90.0


@torch.no_grad()
def logits_for(model, classes, root: Path, device):
    items = [(f, i, False) for i, c in enumerate(classes) for f in files(root, c)]
    out, ys = [], []
    for x, y in torch.utils.data.DataLoader(
        Images(items, EVAL_TF), batch_size=64, num_workers=4
    ):
        out.append(model(x.to(device)).float().cpu())
        ys.append(y)
    return torch.cat(out), torch.cat(ys)


def finish(name: str) -> dict:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    ckpt_path = ROOT / "models" / f"{name}_model.pt"
    model, classes = load(ckpt_path)
    model.to(device)
    data = ROOT / "data" / DATA[name]
    val_z, val_y = logits_for(model, classes, data / "val", device)
    test_z, test_y = logits_for(model, classes, data / "test", device)
    t = fit_temperature(val_z, val_y)
    pred = test_z.argmax(1)
    acc = float(pred.eq(test_y).float().mean() * 100)
    per = {
        c: round(float(pred[test_y == i].eq(i).float().mean() * 100), 1)
        for i, c in enumerate(classes)
        if (test_y == i).any()
    }
    report = {
        "test_accuracy": round(acc, 2),
        "per_class": per,
        "temperature": round(t, 4),
        "ece_before": round(ece(F.softmax(test_z, 1), test_y), 4),
        "ece_after": round(ece(F.softmax(test_z / t, 1), test_y), 4),
        "n_test": len(test_y),
    }
    print(
        f"[{name}] test {acc:.2f}% (n={len(test_y)}) T={t:.3f} per class {per}",
        flush=True,
    )
    if acc < MIN_ACCURACY:
        print(
            f"[{name}] REJECTED: below {MIN_ACCURACY}% - not made servable", flush=True
        )
        return report | {"kept": False}
    cal_path = ROOT / "models" / "calibration.json"
    cal = json.loads(cal_path.read_text(encoding="utf-8"))
    cal[name] = {
        "temperature": report["temperature"],
        "test_accuracy_single_view": report["test_accuracy"],
        "ece_test_before": report["ece_before"],
        "ece_test_after": report["ece_after"],
        "n_test": report["n_test"],
        "fitted": time.strftime("%Y-%m-%d"),
    }
    cal_path.write_text(json.dumps(cal, indent=2), encoding="utf-8")
    (ROOT / "models" / f"{name}_classes.json").write_text(
        json.dumps({"classes": classes}, indent=2), encoding="utf-8"
    )
    onnx_dir = ROOT / "models" / "onnx"
    onnx_dir.mkdir(exist_ok=True)
    model.cpu().eval()
    torch.onnx.export(
        model,
        torch.zeros(1, 3, 224, 224),
        str(onnx_dir / f"{name}_model.onnx"),
        input_names=["image"],
        output_names=["logits"],
        opset_version=17,
        dynamo=False,
    )
    (onnx_dir / f"{name}_model.json").write_text(
        json.dumps(
            {"name": name, "classes": classes, "architecture": "efficientnet_v2_s"},
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[{name}] KEPT: classes, calibration and ONNX written", flush=True)
    return report | {"kept": True}


if __name__ == "__main__":
    for n in sys.argv[1:] or list(DATA):
        finish(n)
