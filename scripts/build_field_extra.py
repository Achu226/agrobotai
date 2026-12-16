"""
Builds data/disease_field_extra/{train,val,test}/<class>/ from open (CC BY 4.0, Project-AgML on Hugging Face) real
field photos:
  - our crops photographed outdoors (TOM2024: tomato and maize; potato field photos) -> existing disease classes
  - home-garden plants with labelled diseases: rose (black spot, insect holes, healthy) and money plant -> their own classes
  - real photos of plants we do NOT support (black gram, three-plant set) -> Other_plant, so the model says
    "not a supported plant"

Only the "raw" files are used (never the "augmented" copies, which would put copies of a test photo in training).
Near-duplicates are grouped (rotation-proof fingerprints) and a whole group goes to one split.

    python scripts/build_field_extra.py download   # ~2.3 GB into data/new_raw/field_extra/
    python scripts/build_field_extra.py labels     # print each file's label counts (check the mapping)
    python scripts/build_field_extra.py build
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
import pyarrow.parquet as pq
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.build_extended_dataset import assign_splits, fingerprints, groups, save  # noqa: E402

RAW = ROOT / "data/new_raw/field_extra"
OUT = ROOT / "data/disease_field_extra"
HF = "https://huggingface.co/datasets/Project-AgML/{repo}/resolve/main/{path}"
FILES = {
    "TOM2024_disease_classification": ["raw/train-00000-of-00001.parquet"],
    "potato_leaf_disease_classification": [
        "data/train-00000-of-00002.parquet",
        "data/train-00001-of-00002.parquet",
    ],
    # The rose files are sorted by label: these 4 of 10 hold black spot, insect hole and ~400 healthy photos (the other
    # files are more healthy photos and yellow mosaic virus, a class the app does not have)
    "RoseLeafInsight_disease_classification": [f"raw/train-{i:05d}-of-00010.parquet" for i in (0, 1, 6, 7)],
    "money_plant_disease_classification": ["data/train-00000-of-00001.parquet"],
    "blackgram_plant_leaf_disease_classification": [
        "data/train-00000-of-00001.parquet"
    ],
    "three_plant_leaf_disease_classification": ["raw/train-00000-of-00001.parquet"],
}
# (dataset, crop or None, label) -> our class. Labels not listed are not used.
CROP_MAP = {
    ("TOM2024_disease_classification", "tomato", "healthy-leaf"): "Tomato_healthy",
    (
        "TOM2024_disease_classification",
        "tomato",
        "tomato-late-blight-d",
    ): "Tomato_Late_blight",
    # Alternaria solani is the early blight fungus
    ("TOM2024_disease_classification", "tomato", "alternaria-d"): "Tomato_Early_blight",
    ("TOM2024_disease_classification", "maize", "healthy-leaf"): "Maize_healthy",
    (
        "TOM2024_disease_classification",
        "maize",
        "helminthosporiosis-d",
    ): "Maize_northern_leaf_blight",
    ("potato_leaf_disease_classification", None, "Healthy"): "Potato___healthy",
    ("potato_leaf_disease_classification", None, "Phytopthora"): "Potato___Late_blight",
    ("RoseLeafInsight_disease_classification", None, "Black Spot"): "Rose_leaf_spot",
    ("RoseLeafInsight_disease_classification", None, "Healthy Leaf"): "Rose_healthy",
    ("RoseLeafInsight_disease_classification", None, "Insect  Hole"): "Rose_insect_damage",  # two spaces in the set
    ("money_plant_disease_classification", None, "Bacterial wilt disease"): "Money_plant_bacterial_wilt",
    ("money_plant_disease_classification", None, "Healthy"): "Money_plant_healthy",
    ("money_plant_disease_classification", None, "Manganese Toxicity"): "Money_plant_manganese_toxicity",
}
OTHER_SETS = (
    "blackgram_plant_leaf_disease_classification",
    "three_plant_leaf_disease_classification",
)
CLASS_CAP = 700  # photos per (dataset, class) for our crops
OTHER_CAP = 500  # photos per other-plant dataset
PREFIX = {
    "TOM2024_disease_classification": "field_tom2024",
    "potato_leaf_disease_classification": "field_potato",
    "RoseLeafInsight_disease_classification": "field_rose",
    "money_plant_disease_classification": "field_money",
}


def download() -> None:
    for repo, paths in FILES.items():
        for p in paths:
            dest = RAW / repo / p.replace("/", "_")
            if dest.exists():
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            print("downloading", repo, p, flush=True)
            tmp = dest.with_suffix(".part")
            urllib.request.urlretrieve(HF.format(repo=repo, path=p), tmp)
            tmp.rename(dest)


def rows(path: Path, batch_size: int = 32):
    """(crop or None, label name, jpeg bytes) for every row; the crop column exists only in some sets."""
    pf = pq.ParquetFile(path)
    feats = json.loads(pf.schema_arrow.metadata[b"huggingface"])["info"]["features"]
    image_col = next(
        k for k, v in feats.items() if isinstance(v, dict) and v.get("_type") == "Image"
    )
    label_col = next(
        k for k, v in feats.items() if isinstance(v, dict) and "names" in v
    )
    crop_col = next((k for k in ("crop_type", "crop") if k in feats), None)
    names = feats[label_col]["names"]
    cols = [image_col, label_col] + ([crop_col] if crop_col else [])
    for batch in pf.iter_batches(batch_size=batch_size, columns=cols):
        crops = (
            batch.column(crop_col).to_pylist() if crop_col else [None] * batch.num_rows
        )
        for img, label, crop in zip(
            batch.column(image_col).to_pylist(),
            batch.column(label_col).to_pylist(),
            crops,
        ):
            yield (
                (str(crop).strip().lower() if crop else None),
                names[label] if isinstance(names, list) else names[str(label)],
                img["bytes"],
            )


def labels() -> None:
    for repo in FILES:
        c = Counter(
            (crop, label)
            for f in sorted((RAW / repo).glob("*.parquet"))
            for crop, label, _ in rows(f)
        )
        print(repo, dict(c.most_common()), flush=True)


def collect() -> dict[str, list[tuple[str, bytes]]]:
    rng = random.Random(42)
    items: dict[str, list[tuple[str, bytes]]] = defaultdict(list)
    for repo in FILES:
        found: dict[str, list[bytes]] = defaultdict(list)
        for f in sorted((RAW / repo).glob("*.parquet")):
            for crop, label, data in rows(f):
                # onion is an unsupported crop: its real field leaf photos teach "not a supported plant"
                onion = crop == "onion" and not label.endswith("-p")
                cls = (
                    "Other_plant"
                    if repo in OTHER_SETS or onion
                    else CROP_MAP.get((repo, crop, label))
                )
                if cls:
                    found[cls].append(data)
        for cls, photos in found.items():
            rng.shuffle(photos)
            cap = OTHER_CAP if cls == "Other_plant" else CLASS_CAP
            prefix = (
                f"other_{repo.split('_')[0].lower()}"
                if cls == "Other_plant"
                else PREFIX[repo]
            )
            items[cls] += [(prefix, d) for d in photos[:cap]]
    return items


def build() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    counts: Counter = Counter()
    rng = random.Random(1337)
    for cls, photos in sorted(collect().items()):
        imgs, prints = [], []
        for source, data in photos:
            try:
                img = Image.open(io.BytesIO(data))
                img.load()
                img = img.convert("RGB")
                img.thumbnail((384, 384))  # rose photos are ~3000 px: keep only the small copy in memory
            except Exception:  # noqa: BLE001 - unreadable file: skip it
                continue
            imgs.append((source, img))
            prints.append(fingerprints(img))
        members = defaultdict(list)
        for i, g in enumerate(groups(np.stack(prints))):
            members[g].append(i)
        member_list = list(members.values())
        for group, split in zip(
            member_list, assign_splits([len(m) for m in member_list], rng)
        ):
            for i in group:
                source, img = imgs[i]
                save(img, OUT / split / cls / f"{source}_{i:05d}.jpg")
                counts[(cls, split)] += 1
        print(
            f"{cls:28s} {len(imgs):5d} photos, {len(members):5d} unique | "
            f"train {counts[(cls, 'train')]} val {counts[(cls, 'val')]} test {counts[(cls, 'test')]}",
            flush=True,
        )
    (OUT / "sources.json").write_text(
        json.dumps(
            {
                "classes": sorted({c for c, _ in counts}),
                "counts": {f"{c}/{s}": n for (c, s), n in sorted(counts.items())},
                "licences": {
                    repo: "CC BY 4.0 (Project-AgML on Hugging Face)" for repo in FILES
                },
            },
            indent=1,
        ),
        encoding="utf-8",
    )
    print("total", sum(counts.values()), "photos in", OUT)
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "download":
        download()
    elif cmd == "labels":
        labels()
    else:
        sys.exit(build())
