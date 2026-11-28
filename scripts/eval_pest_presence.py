"""
"Is a pest there or not?" for two pest models on the same held-out photos.

    python scripts/eval_pest_presence.py [models/pest_model.pt] [models/pest_model_open.pt]

  pest photos     data/pest_open/test/<pest>   (CC BY rice + tomato pests)  and data/pest/test/<pest> (old set)
  no-pest leaves  data/pest/test/no_pest + data/plantdoc_v2/test (outdoor leaves without insects)
A model "finds a pest" when its top class is not no_pest. Also prints each model's exact-class accuracy on its own classes.
"""

from __future__ import annotations

import sys
from pathlib import Path

import torch
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.compare_disease_models import load  # noqa: E402
from scripts.train_field_model import EVAL_TF, Images, files  # noqa: E402

NO = "no_pest"


def folder_items(root: Path, only: str | None = None) -> list[tuple[Path, str]]:
    return [
        (f, d.name)
        for d in sorted(p for p in root.iterdir() if p.is_dir())
        if only in (None, d.name)
        for f in files(root, d.name)
    ]


SETS = {
    "pests, open set (rice+tomato)": [
        x for x in folder_items(ROOT / "data/pest_open/test") if x[1] != NO
    ],
    "pests, old set": [x for x in folder_items(ROOT / "data/pest/test") if x[1] != NO],
    "leaves without pests (lab)": folder_items(ROOT / "data/pest/test", NO),
    "leaves without pests (outdoor)": folder_items(ROOT / "data/plantdoc_v2/test"),
}


def predict(model, classes, items, device) -> list[str]:
    out = []
    with torch.no_grad():
        for x, _ in DataLoader(
            Images([(p, 0, False) for p, _ in items], EVAL_TF),
            batch_size=64,
            num_workers=4,
        ):
            out += [classes[i] for i in model(x.to(device)).argmax(1).cpu().tolist()]
    return out


def main(paths: list[Path]) -> int:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    for path in paths:
        model, classes = load(path)
        model.to(device)
        print(f"== {path.name} ({len(classes)} classes)")
        for name, items in SETS.items():
            preds = predict(model, classes, items, device)
            pests = name.startswith("pests")
            hit = sum((p != NO) == pests for p in preds)
            exact = [(p == t) for p, (_, t) in zip(preds, items) if t in classes]
            extra = (
                f" | exact class {100 * sum(exact) / len(exact):.1f}% ({len(exact)})"
                if pests and exact
                else ""
            )
            label = "pest found" if pests else "no false alarm"
            print(
                f"  {name:32s} n={len(items):4d}  {label}: {100 * hit / len(items):5.1f}%{extra}",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    args = [Path(a) for a in sys.argv[1:]] or [
        ROOT / "models/pest_model.pt",
        ROOT / "models/pest_model_open.pt",
    ]
    sys.exit(main(args))
