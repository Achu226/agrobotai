"""
Builds two more datasets from Project-AgML on Hugging Face (all CC BY 4.0), original photos only ("raw", never the
augmented copies), split 70/15/15 with near-duplicates (rotations/flips) kept in one split:

  data/produce_quality/{train,val,test}/{fresh,rotten,not_produce}
      tomato_quality_classification (Fresh/Rotten) + fresh_rotten_fruit_classification (8 fruits, fresh/rotten);
      not_produce = leaf photos already on disk (data/disease_ext, PlantVillage CC BY-SA / PlantDoc CC BY), so a leaf
      is not graded as fruit
  data/banana_nutrient/{train,val,test}/<Boron|Calcium|Healthy|Iron|Magnesium|Manganese|Potassium|Sulphur|Zinc>
      banana_leaf_nutrient_classification

    python scripts/build_produce_datasets.py
"""

from __future__ import annotations

import io
import json
import random
import shutil
import sys
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.build_extended_dataset import (
    assign_splits,
    fingerprints,
    groups,
    parquet_images,
    save,
)  # noqa: E402

RAW = ROOT / "data" / "new_raw" / "agml_produce"
HF = "https://huggingface.co/datasets/Project-AgML/{repo}/resolve/main/{path}"
SOURCES = {
    "produce_quality": [
        ("tomato_quality_classification", ["raw/train-00000-of-00001.parquet"]),
        (
            "fresh_rotten_fruit_classification",
            [f"raw/train-0000{i}-of-00004.parquet" for i in range(4)],
        ),
    ],
    "banana_nutrient": [
        ("banana_leaf_nutrient_classification", ["raw/train-00000-of-00001.parquet"])
    ],
}
NOT_PRODUCE_PER_SPLIT = {"train": 900, "val": 200, "test": 200}


def fetch(repo: str, path: str) -> Path:
    dest = RAW / repo / path.replace("/", "_")
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        print(f"  downloading {repo}/{path}", flush=True)
        tmp = dest.with_suffix(".part")
        urllib.request.urlretrieve(HF.format(repo=repo, path=path), tmp)
        tmp.rename(dest)
    return dest


def build(name: str) -> dict:
    by_class: dict[str, list[Image.Image]] = defaultdict(list)
    for repo, paths in SOURCES[name]:
        for path in paths:
            for label, data in parquet_images(fetch(repo, path), batch_size=8):  # large photos: small batches
                cls = label.lower() if name == "produce_quality" else label
                img = Image.open(io.BytesIO(data)).convert("RGB")
                img.thumbnail((384, 384))  # the size save() stores anyway; keeps memory small
                by_class[cls].append(img)
    out = ROOT / "data" / name
    for split in ("train", "val", "test"):
        shutil.rmtree(out / split, ignore_errors=True)
    rng, counts = random.Random(1337), Counter()
    for cls, imgs in sorted(by_class.items()):
        root_of = groups(np.stack([fingerprints(i) for i in imgs]))
        ids = sorted(set(root_of))
        split_of = dict(zip(ids, assign_splits([root_of.count(g) for g in ids], rng)))
        for k, (img, g) in enumerate(zip(imgs, root_of)):
            save(img, out / split_of[g] / cls / f"{name}_{cls}_{k:05d}.jpg")
            counts[(split_of[g], cls)] += 1
        print(
            f"  {name}/{cls}: {len(imgs)} photos, {len(ids)} after merging near-duplicates",
            flush=True,
        )
    if (
        name == "produce_quality"
    ):  # leaves (not produce), taken from the existing leaf splits
        for split, n in NOT_PRODUCE_PER_SPLIT.items():
            leaves = sorted((ROOT / "data/disease_ext" / split).rglob("*.jpg"))
            for f in random.Random(split).sample(leaves, min(n, len(leaves))):
                dest = out / split / "not_produce" / f"leaf_{f.parent.name}_{f.name}"
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dest)
                counts[(split, "not_produce")] += 1
    classes = sorted({c for _, c in counts})
    info = {
        "classes": classes,
        "licence": "CC BY 4.0 (Project-AgML); not_produce leaves CC BY-SA 3.0 / CC BY 4.0",
        "sources": [
            f"https://huggingface.co/datasets/Project-AgML/{r}"
            for r, _ in SOURCES[name]
        ],
        "counts": {
            s: {c: counts[(s, c)] for c in classes} for s in ("train", "val", "test")
        },
    }
    (out / "sources.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(name, {s: sum(v.values()) for s, v in info["counts"].items()}, flush=True)
    return info


if __name__ == "__main__":
    for n in sys.argv[1:] or list(SOURCES):
        build(n)
