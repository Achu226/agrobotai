"""
Makes the small disease model for scans inside the phone (no laptop or Pi needed) and checks it loses no accuracy.

    python scripts/make_phone_model.py [int8 | int8pc | fp16]   (8-bit, 8-bit per channel, 16-bit)

  models/onnx/disease_model.onnx (81 MB, float) -> models/phone/disease_model_int8.onnx (8-bit weights, ~4x smaller)
Then runs both on the held-out lab and field test photos with the same preprocessing as the server
(src.image_utils.prepare_model_input) and prints top-1 accuracy and agreement. The phone copy is only kept when
it loses at most 0.5 points on either set; otherwise the file is deleted.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort
from onnxruntime.quantization import QuantType, quantize_dynamic
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.config import DISEASE_CLASSES  # noqa: E402
from src.image_utils import prepare_model_input  # noqa: E402

SRC = ROOT / "models/onnx/disease_model.onnx"
OUT_DIR = ROOT / "models/phone"
OUT = OUT_DIR / "disease_model_phone.onnx"
MAX_LOSS = 0.5
SETS = {
    "lab": ROOT / "data/disease/test",
    "field": ROOT / "data/plantdoc_v2/test",
    "added crops": ROOT / "data/disease_ext/test",
}
PER_CLASS = 25  # photos per class per set (keeps the CPU run short)


def items(root: Path):
    idx = {v: k for k, v in DISEASE_CLASSES.items()}
    for d in sorted(p for p in root.iterdir() if p.is_dir() and p.name in idx):
        for f in sorted(d.iterdir())[:PER_CLASS]:
            yield f, idx[d.name]


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    variant = sys.argv[1] if len(sys.argv) > 1 else "int8"
    if variant == "fp16":  # half-precision weights: half the size, nearly lossless
        import onnx
        from onnxconverter_common import float16

        onnx.save(float16.convert_float_to_float16(onnx.load(str(SRC)), keep_io_types=True), str(OUT))
    else:
        quantize_dynamic(str(SRC), str(OUT), weight_type=QuantType.QUInt8, per_channel=variant == "int8pc")
    meta = json.loads(
        (ROOT / "models/onnx/disease_model.json").read_text(encoding="utf-8")
    )
    sessions = {
        name: ort.InferenceSession(str(p), providers=["CPUExecutionProvider"])
        for name, p in (("float", SRC), ("int8", OUT))
    }
    inp = sessions["float"].get_inputs()[0].name
    mean, std = (
        np.array(meta.get("mean", [0.485, 0.456, 0.406]), np.float32),
        np.array(meta.get("std", [0.229, 0.224, 0.225]), np.float32),
    )
    report, ok = {}, True
    for name, root in SETS.items():
        if name == "added crops" and len(DISEASE_CLASSES) <= 16:
            continue  # the 16-class model has no added crops
        right = {"float": 0, "int8": 0}
        agree = n = 0
        for f, label in items(root):
            x = prepare_model_input(
                np.asarray(Image.open(f).convert("RGB"))
            )  # (1, H, W, 3) float 0..1
            x = ((x - mean) / std).transpose(0, 3, 1, 2).astype(np.float32)
            preds = {
                k: int(np.argmax(s.run(None, {inp: x})[0])) for k, s in sessions.items()
            }
            for k, p in preds.items():
                right[k] += p == label
            agree += preds["float"] == preds["int8"]
            n += 1
        acc = {k: round(100 * v / n, 2) for k, v in right.items()}
        report[name] = {"n": n, **acc, "agree_pct": round(100 * agree / n, 2)}
        ok &= acc["float"] - acc["int8"] <= MAX_LOSS
        print(
            f"{name:12s} n={n:4d} float {acc['float']:6.2f}% int8 {acc['int8']:6.2f}% same answer {report[name]['agree_pct']}%",
            flush=True,
        )
    size = OUT.stat().st_size / 1e6
    print(
        f"phone model {size:.1f} MB (float {SRC.stat().st_size / 1e6:.1f} MB) -> {'KEPT' if ok else 'REJECTED'}"
    )
    if ok:
        shutil.copy2(
            ROOT / "models/onnx/disease_model.json", OUT_DIR / "disease_model.json"
        )
        (OUT_DIR / "phone_model_check.json").write_text(
            json.dumps({"size_mb": round(size, 1), "sets": report}, indent=1)
        )
    else:
        OUT.unlink()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
