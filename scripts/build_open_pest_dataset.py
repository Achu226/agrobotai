"""
Builds an openly licensed pest dataset (CC BY 4.0) so the pest model can be published:
  Paddy Field Pest Image Dataset, Mendeley 10.17632/y5hwbhrn5m.3  - 6 rice pests, real field phone photos (raw originals)
  A database of eight common tomato pest images, Mendeley 10.17632/s62zm6djd2.1 - 8 tomato pests (originals)
  no_pest: the leaf photos already in data/pest/*/no_pest (PlantVillage CC BY-SA 3.0, PlantDoc CC BY 4.0)

Download + unpack first (see data/pest_open/raw/, done by hand: the zips nest further zips and .7z files).
Near-duplicates (rotations/flips included) are kept in one split: scripts/build_extended_dataset.py helpers.

    python scripts/build_open_pest_dataset.py   -> data/pest_open/{train,val,test}/<class>/ + sources.json
"""

from __future__ import annotations

import json
import random
import shutil
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.build_extended_dataset import assign_splits, fingerprints, groups, save  # noqa: E402

RAW = ROOT / "data" / "pest_open" / "raw"
OUT = ROOT / "data" / "pest_open"
PADDY = {
    "Brown Planthopper": "brown_planthopper",
    "Green Leafhoppers": "green_leafhopper",
    "Leaf Folders": "rice_leaf_folder",
    "Rice Bug": "rice_bug",
    "Stem Borer": "stem_borer",
    "Whorl-Maggot": "whorl_maggot",
}
TOMATO = {
    "BA": "whitefly",
    "HA": "fruit_borer",
    "MP": "green_peach_aphid",
    "SE": "beet_armyworm",
    "SL": "tobacco_cutworm",
    "TP": "thrips",
    "TU": "spider_mite",
    "ZC": "melon_fruit_fly",
}
EXTS = (".jpg", ".jpeg", ".png")


def sources() -> dict[str, list[Path]]:
    out: dict[str, list[Path]] = {}
    for folder, cls in PADDY.items():
        out[cls] = sorted(
            p
            for p in (RAW / "paddy/raw_photos/raw data" / folder).iterdir()
            if p.suffix.lower() in EXTS
        )
    for code, cls in TOMATO.items():
        out[cls] = sorted(
            p
            for p in (
                RAW / "tomato8/originals/Original image of tomato pest" / code
            ).iterdir()
            if p.suffix.lower() in EXTS
        )
    return out


def main() -> int:
    rng = random.Random(1337)
    for split in ("train", "val", "test"):
        shutil.rmtree(OUT / split, ignore_errors=True)
    counts: Counter = Counter()
    for cls, files in sources().items():
        imgs = [Image.open(f) for f in files]
        hashes = np.stack([fingerprints(i) for i in imgs])
        root_of = groups(hashes)
        ids = sorted(set(root_of))
        split_of_group = dict(
            zip(ids, assign_splits([root_of.count(g) for g in ids], rng))
        )
        for f, img, g in zip(files, imgs, root_of):
            split = split_of_group[g]
            save(img, OUT / split / cls / f"{cls}_{f.stem}.jpg")
            counts[(split, cls)] += 1
        print(
            f"{cls:20s} {len(files):4d} photos, {len(ids):4d} after merging near-duplicates",
            flush=True,
        )
    for split in (
        "train",
        "val",
        "test",
    ):  # leaves without insects, same split as the existing pest data
        for f in (ROOT / "data/pest" / split / "no_pest").iterdir():
            dest = OUT / split / "no_pest" / f.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
            counts[(split, "no_pest")] += 1
    classes = sorted({c for _, c in counts})
    (OUT / "sources.json").write_text(
        json.dumps(
            {
                "classes": classes,
                "licence": "CC BY 4.0 (pest photos); no_pest leaves CC BY-SA 3.0 / CC BY 4.0",
                "sources": [
                    "Mendeley Data 10.17632/y5hwbhrn5m.3",
                    "Mendeley Data 10.17632/s62zm6djd2.1",
                    "data/pest no_pest",
                ],
                "counts": {
                    s: {c: counts[(s, c)] for c in classes}
                    for s in ("train", "val", "test")
                },
            },
            indent=1,
        ),
        encoding="utf-8",
    )
    for s in ("train", "val", "test"):
        print(s, sum(counts[(s, c)] for c in classes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
