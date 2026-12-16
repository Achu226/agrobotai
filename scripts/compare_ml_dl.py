"""
Classical machine learning vs deep learning on the same leaf photos (for the paper's comparison table).

    python scripts/compare_ml_dl.py      -> logs/ml_vs_dl.json + logs/ml_vs_dl.md

Data: the 15 PlantVillage classes (tomato, potato, pepper).
  train  data/disease/train (lab) + data/plantdoc_v2/train (field photos of the same classes)
  test A data/disease/test (lab)          test B data/plantdoc_v2/test (field, the hard one)
Methods:
  1-3  SVM (RBF), Random Forest, XGBoost on hand-made features: HSV colour histograms + colour moments,
       LBP texture histogram, HOG edge histogram (the classic plant-disease pipeline)
  4    SVM on frozen ImageNet EfficientNetV2-S features (deep features + classical classifier, no fine-tuning)
  5    the deployed AGROBOTAI model (EfficientNetV2-S fine-tuned, 54 classes: it must also rule out 39 other classes)
Reports accuracy and macro-F1 on both test sets, training time and time per photo.
"""
from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import torch
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from torch.utils.data import DataLoader
from torchvision import models
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.compare_disease_models import load  # noqa: E402
from scripts.train_field_model import EVAL_TF, Images, files  # noqa: E402

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def hog(gray: np.ndarray, cell: int = 16, bins: int = 9) -> np.ndarray:
    """Dalal-Triggs HOG: unsigned gradient-direction histograms per cell, L2-normalised over 2x2-cell blocks
    (OpenCV 5 no longer ships cv2.HOGDescriptor). 128x128 -> 7x7 blocks x 36 = 1764 numbers."""
    g = gray.astype(np.float32)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=1), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=1)
    mag, ang = np.hypot(gx, gy), np.rad2deg(np.arctan2(gy, gx)) % 180
    b = np.minimum((ang / (180 / bins)).astype(int), bins - 1)
    n = g.shape[0] // cell
    hist = np.zeros((n, n, bins), np.float32)
    for i in range(n):
        for j in range(n):
            sl = (slice(i * cell, (i + 1) * cell), slice(j * cell, (j + 1) * cell))
            hist[i, j] = np.bincount(b[sl].ravel(), weights=mag[sl].ravel(), minlength=bins)
    blocks = np.stack([hist[i:i + 2, j:j + 2].ravel() for i in range(n - 1) for j in range(n - 1)])
    return (blocks / np.sqrt((blocks ** 2).sum(1, keepdims=True) + 1e-6)).ravel()


def dataset(classes: list[str], *roots: str) -> tuple[list[Path], np.ndarray]:
    items = [(f, i) for r in roots for i, c in enumerate(classes) for f in files(ROOT / r, c)]
    return [f for f, _ in items], np.array([i for _, i in items])


def lbp_hist(gray: np.ndarray) -> np.ndarray:
    """8-neighbour local binary pattern histogram (256 bins, normalised)."""
    c = gray[1:-1, 1:-1]
    code = np.zeros_like(c, dtype=np.uint8)
    for bit, (dy, dx) in enumerate([(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]):
        code |= (gray[1 + dy: gray.shape[0] - 1 + dy, 1 + dx: gray.shape[1] - 1 + dx] >= c).astype(np.uint8) << bit
    h = np.bincount(code.ravel(), minlength=256).astype(np.float32)
    return h / h.sum()


def handmade(path: Path) -> np.ndarray:
    img = cv2.resize(cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR), (128, 128))
    hsv, lab = cv2.cvtColor(img, cv2.COLOR_BGR2HSV), cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    hists = [cv2.calcHist([hsv], [ch], None, [n], [0, top]).ravel() for ch, n, top in ((0, 32, 180), (1, 16, 256), (2, 16, 256))]
    colour = np.concatenate([h / h.sum() for h in hists])
    moments = np.concatenate([np.r_[x.reshape(-1, 3).mean(0), x.reshape(-1, 3).std(0)] for x in (hsv, lab)]) / 255.0
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return np.concatenate([colour, moments, lbp_hist(gray), hog(gray)]).astype(np.float32)


def handmade_all(paths: list[Path]) -> np.ndarray:
    with ThreadPoolExecutor(8) as pool:  # OpenCV releases the GIL
        return np.stack(list(pool.map(handmade, paths)))


def deep_features(paths: list[Path]) -> np.ndarray:
    net = models.efficientnet_v2_s(weights="IMAGENET1K_V1")
    net.classifier = torch.nn.Identity()  # 1280-number feature vector per photo
    net = net.to(DEVICE).eval()
    out = []
    with torch.no_grad():
        for x, _ in DataLoader(Images([(p, 0, False) for p in paths], EVAL_TF), batch_size=64, num_workers=4):
            out.append(net(x.to(DEVICE)).cpu().numpy())
    return np.concatenate(out)


def scores(y_true, y_pred) -> tuple[float, float]:
    return round(100 * accuracy_score(y_true, y_pred), 2), round(100 * f1_score(y_true, y_pred, average="macro"), 2)


def main() -> int:
    deployed, deployed_classes = load(ROOT / "models" / "disease_model.pt")
    classes = sorted(c for c in deployed_classes if (ROOT / "data/disease/train" / c).is_dir())
    tr_p, tr_y = dataset(classes, "data/disease/train", "data/plantdoc_v2/train")
    a_p, a_y = dataset(classes, "data/disease/test")
    b_p, b_y = dataset(classes, "data/plantdoc_v2/test")
    print(f"{len(classes)} classes | train {len(tr_p)} | test lab {len(a_p)} | test field {len(b_p)}", flush=True)
    rows = []

    def run(name, model, x_tr, x_a, x_b):
        t0 = time.time()
        model.fit(x_tr, tr_y)
        train_s = time.time() - t0
        t0 = time.time()
        pa, pb = model.predict(x_a), model.predict(x_b)
        ms = 1000 * (time.time() - t0) / (len(x_a) + len(x_b))
        (la, lf), (fa, ff) = scores(a_y, pa), scores(b_y, pb)
        rows.append({"method": name, "lab_acc": la, "lab_f1": lf, "field_acc": fa, "field_f1": ff,
                     "train_s": round(train_s, 1), "ms_per_photo": round(ms, 2)})
        print(rows[-1], flush=True)

    t0 = time.time()
    h_tr, h_a, h_b = handmade_all(tr_p), handmade_all(a_p), handmade_all(b_p)
    feat_ms = 1000 * (time.time() - t0) / (len(tr_p) + len(a_p) + len(b_p))
    print(f"hand-made features: {h_tr.shape[1]} numbers per photo, {feat_ms:.1f} ms per photo", flush=True)
    run("SVM (RBF) on colour+LBP+HOG", make_pipeline(StandardScaler(), SVC(C=10, gamma="scale")), h_tr, h_a, h_b)
    run("Random Forest (500 trees) on colour+LBP+HOG", RandomForestClassifier(500, n_jobs=-1, random_state=0), h_tr, h_a, h_b)
    run("XGBoost (400 rounds) on colour+LBP+HOG",
        XGBClassifier(n_estimators=400, max_depth=6, learning_rate=0.1, tree_method="hist",
                      device="cuda" if DEVICE.type == "cuda" else "cpu", random_state=0), h_tr, h_a, h_b)

    d_tr, d_a, d_b = deep_features(tr_p), deep_features(a_p), deep_features(b_p)
    run("SVM on frozen ImageNet EfficientNetV2-S features", make_pipeline(StandardScaler(), SVC(C=10, gamma="scale")),
        d_tr, d_a, d_b)

    deployed = deployed.to(DEVICE).eval()
    to_dep = [deployed_classes.index(c) for c in classes]
    t0 = time.time()
    preds = []
    for paths, ys in ((a_p, a_y), (b_p, b_y)):
        out = []
        with torch.no_grad():
            for x, _ in DataLoader(Images([(p, to_dep[y], False) for p, y in zip(paths, ys)], EVAL_TF), batch_size=64, num_workers=4):
                out += deployed(x.to(DEVICE)).argmax(1).cpu().tolist()
        preds.append(np.array(out))
    ms = 1000 * (time.time() - t0) / (len(a_p) + len(b_p))
    (la, lf), (fa, ff) = scores([to_dep[y] for y in a_y], preds[0]), scores([to_dep[y] for y in b_y], preds[1])
    rows.append({"method": "AGROBOTAI EfficientNetV2-S (fine-tuned, 54 classes)", "lab_acc": la, "lab_f1": lf,
                 "field_acc": fa, "field_f1": ff, "train_s": None, "ms_per_photo": round(ms, 2)})
    print(rows[-1], flush=True)

    info = {"classes": classes, "n_train": len(tr_p), "n_test_lab": len(a_p), "n_test_field": len(b_p),
            "handmade_features": int(h_tr.shape[1]), "device": str(DEVICE), "rows": rows}
    (ROOT / "logs/ml_vs_dl.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    md = ["| Method | Lab acc % | Lab macro-F1 % | Field acc % | Field macro-F1 % | Train time (s) | ms / photo |",
          "|---|---|---|---|---|---|---|"]
    md += [f"| {r['method']} | {r['lab_acc']} | {r['lab_f1']} | {r['field_acc']} | {r['field_f1']} | "
           f"{r['train_s'] if r['train_s'] is not None else 'trained earlier'} | {r['ms_per_photo']} |" for r in rows]
    md.append(f"\n{len(classes)} classes; train {len(tr_p)} photos (lab + field); test {len(a_p)} lab, {len(b_p)} field "
              f"(PlantDoc). Classical rows also spend {feat_ms:.1f} ms per photo on feature extraction.")
    (ROOT / "logs/ml_vs_dl.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
