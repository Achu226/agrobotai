"""
Builds the pest dataset from IP102 (Wu et al., CVPR 2019; 75,222 photos of 102 insect pests), downloaded from
Hugging Face EnmmmmOvO/insect-pest-dataset -> data/new_raw/ip102 (uploader says MIT; the original IP102 licence is
unclear: fine for research, check before commercial use. Cite: Wu X. et al., "IP102: A Large-Scale Benchmark Dataset
for Insect Pest Recognition", CVPR 2019).

Only IP102 classes that match a pest the app already has a name and severity for (src/config.py PEST_DISPLAY_NAMES)
are used; several IP102 species can form one app class (e.g. all aphid species -> aphids). Labels are 0-based:
label = line number in IP102 classes.txt - 1 (checked on sample photos: 0 = rice leaf roller, 24 = aphids).
IP102's own splits are pooled and re-split by near-duplicate group, so no rotated/flipped copy of a test photo is
trained on. no_pest leaves come from data/pest/*/no_pest (scripts/build_no_pest_class.py), same split.

    python scripts/build_ip102_pest_dataset.py   -> data/pest_ip102/{train,val,test}/<class>/ + sources.json
"""

from __future__ import annotations

import io
import json
import random
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.build_extended_dataset import MAX_SIDE, assign_splits, fingerprints, groups, save  # noqa: E402
from src.config import PEST_DISPLAY_NAMES  # noqa: E402

RAW = ROOT / "data" / "new_raw" / "ip102"
OUT = ROOT / "data" / "pest_ip102"
CAP = 2000  # photos per app class at most, so a few huge IP102 classes do not swamp the rest
# app class -> IP102 class numbers as written in classes.txt (1-based)
IP102 = {
    "rice_leaf_folder": [1],                          # rice leaf roller (Cnaphalocrocis medinalis)
    "stem_borer": [4, 5, 23],                         # asiatic rice borer, yellow rice borer, corn borer
    "brown_planthopper": [8],
    "green_leafhopper": [12],                         # rice leafhopper (Nephotettix)
    "mites": [22, 32, 33, 62, 64, 75, 76],            # red spider, penthaleus, longlegged spider mite, ... citrus mites
    "armyworm": [24],
    "aphids": [25, 28, 29, 30, 53, 90, 91, 92],       # aphids, grain aphids, green bug, oat aphid, alfalfa and citrus aphids
    "sawfly": [35],                                   # wheat sawfly
    "beetle": [38, 50, 51, 52, 63],                   # flea beetle, blister beetles, oides decempunctata
    "beet_armyworm": [40],
    "grasshopper": [49],                              # Locustoidea
    "thrips": [13, 34, 54, 55, 93],
    "whitefly": [72, 83],                             # Trialeurodes vaporariorum, Aleurocanthus spiniferus
    "tobacco_cutworm": [87],                          # Prodenia (Spodoptera) litura
}
LABEL_TO_CLASS = {n - 1: cls for cls, nums in IP102.items() for n in nums}


def main() -> int:
    assert set(IP102) <= set(PEST_DISPLAY_NAMES), set(IP102) - set(PEST_DISPLAY_NAMES)
    assert len(LABEL_TO_CLASS) == sum(len(v) for v in IP102.values()), "an IP102 class is mapped twice"
    files = sorted((RAW / "data").glob("*.parquet"))
    if len(files) < 7:  # train 4 + validation 1 + test 2
        print(f"Expected 7 parquet files in {RAW / 'data'}, found {len(files)}: finish the download first")
        return 1
    shutil.rmtree(OUT, ignore_errors=True)
    raw: dict[str, list[bytes]] = defaultdict(list)  # compressed bytes only: the decoded photos would not fit in RAM
    for f in files:
        for b in pq.ParquetFile(f).iter_batches(batch_size=256, columns=["image", "label"]):
            for img, lab in zip(b.column("image").to_pylist(), b.column("label").to_pylist()):
                if lab in LABEL_TO_CLASS:
                    raw[LABEL_TO_CLASS[lab]].append(img["bytes"])
    rng = random.Random(1337)
    counts: Counter = Counter()
    for cls in sorted(raw):
        data = raw.pop(cls)
        rng.shuffle(data)
        imgs = []
        for d in data[:CAP]:
            try:
                img = Image.open(io.BytesIO(d))
                img.load()
                img = img.convert("RGB")
                img.thumbnail((MAX_SIDE, MAX_SIDE))
            except Exception:  # noqa: BLE001 - unreadable photo: skip it, never invent data
                continue
            imgs.append(img)
        grp = groups(np.stack([fingerprints(i) for i in imgs]))
        members = defaultdict(list)
        for i, g in enumerate(grp):
            members[g].append(i)
        member_list = list(members.values())
        for group, split in zip(member_list, assign_splits([len(m) for m in member_list], rng)):
            for i in group:
                save(imgs[i], OUT / split / cls / f"ip102_{i:05d}.jpg")
                counts[(cls, split)] += 1
        print(f"{cls:20s} {len(data):5d} in IP102, {len(imgs):5d} used, {len(members):5d} unique | "
              f"train {counts[(cls, 'train')]} val {counts[(cls, 'val')]} test {counts[(cls, 'test')]}", flush=True)
    for split in ("train", "val", "test"):  # leaves without insects, same split as built for them
        for f in sorted((ROOT / "data/pest" / split / "no_pest").iterdir()):
            dest = OUT / split / "no_pest" / f.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
            counts[("no_pest", split)] += 1
    classes = sorted({c for c, _ in counts})
    assert all(counts[(c, s)] for c in classes for s in ("train", "val", "test")), counts
    (OUT / "sources.json").write_text(json.dumps({
        "classes": classes,
        "ip102_classes_used": IP102,
        "counts": {f"{c}/{s}": n for (c, s), n in sorted(counts.items())},
        "licences": {"ip102": "IP102 (Wu et al., CVPR 2019) via Hugging Face EnmmmmOvO/insect-pest-dataset (tagged MIT; "
                              "original licence unclear: research use)",
                     "no_pest": "PlantVillage CC BY-SA 3.0, PlantDoc CC BY 4.0"},
    }, indent=1), encoding="utf-8")
    for s in ("train", "val", "test"):
        print(s, sum(counts[(c, s)] for c in classes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
