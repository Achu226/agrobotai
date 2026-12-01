"""Smaller task models, loaded on first use (not at server start):

  produce          fruit / vegetable quality: fresh, rotten, not_produce (scripts/build_produce_datasets.py)
  banana_nutrient  banana leaf nutrient deficiency (9 classes incl. Healthy)

Files: models/<name>_model.pt (laptop, PyTorch) or models/onnx/<name>_model.onnx + .json (Pi), classes in
models/<name>_classes.json, temperature in models/calibration.json under <name>. Same preprocessing as the disease
model. A label is given only at >= SURE calibrated confidence; otherwise "not sure".
"""

from __future__ import annotations

import json
import threading

import numpy as np

from src.config import INFERENCE_BACKEND, MODELS_DIR
from src.image_utils import prepare_model_input

NAMES = ("produce", "banana_nutrient")
SURE = 0.85
MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)
_lock = threading.Lock()
_loaded: dict[str, dict] = {}


def _load(name: str) -> dict | None:
    with _lock:
        if name in _loaded:
            return _loaded[name]
        try:
            classes = json.loads(
                (MODELS_DIR / f"{name}_classes.json").read_text(encoding="utf-8")
            )["classes"]
            cal = json.loads(
                (MODELS_DIR / "calibration.json").read_text(encoding="utf-8")
            ).get(name, {})
        except (OSError, ValueError, KeyError):
            _loaded[name] = None
            return None
        entry = {"classes": classes, "temperature": float(cal.get("temperature", 1.0))}
        if INFERENCE_BACKEND == "onnx":
            import onnxruntime as ort

            path = MODELS_DIR / "onnx" / f"{name}_model.onnx"
            if not path.exists():
                _loaded[name] = None
                return None
            sess = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
            entry["run"] = lambda x, s=sess: s.run(None, {s.get_inputs()[0].name: x})[0]
        else:
            path = MODELS_DIR / f"{name}_model.pt"
            if not path.exists():
                _loaded[name] = None
                return None
            import torch
            import torch.nn as nn
            from torchvision import models

            ckpt = torch.load(
                str(path), map_location="cpu", weights_only=True
            )  # tensors + class names only
            if list(ckpt["classes"]) != classes:
                raise RuntimeError(
                    f"{name}: class list in the checkpoint does not match {name}_classes.json"
                )
            net = models.efficientnet_v2_s(weights=None)
            net.classifier[1] = nn.Sequential(
                nn.Dropout(0.3), nn.Linear(net.classifier[1].in_features, len(classes))
            )
            net.load_state_dict(ckpt["model_state_dict"])
            device = "cuda" if torch.cuda.is_available() else "cpu"
            net = net.to(device).eval()

            def run(x, net=net, device=device):
                with torch.inference_mode():
                    return net(torch.from_numpy(x).to(device)).float().cpu().numpy()

            entry["run"] = run
        _loaded[name] = entry
        return entry


def available(name: str) -> bool:
    try:
        return _load(name) is not None
    except Exception:  # noqa: BLE001 - a broken optional model must not break scans
        return False


def classify(name: str, image_rgb) -> dict | None:
    """{"label": class or None (not sure), "confidence": %, "top": [{label, confidence}] x3}; None if the model is absent."""
    m = _load(name)
    if m is None:
        return None
    x = (
        ((prepare_model_input(image_rgb) - MEAN) / STD)
        .transpose(0, 3, 1, 2)
        .astype(np.float32)
    )
    z = m["run"](x)[0].astype(np.float64) / m["temperature"]
    p = np.exp(z - z.max())
    p /= p.sum()
    order = np.argsort(p)[::-1][:3]
    top = int(order[0])
    return {
        "label": m["classes"][top] if p[top] >= SURE else None,
        "confidence": round(float(p[top]) * 100, 1),
        "top": [
            {"label": m["classes"][int(i)], "confidence": round(float(p[i]) * 100, 1)}
            for i in order
        ],
    }
