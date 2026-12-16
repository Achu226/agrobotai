"""
Builds data/disease_rice_sethy from the Sethy et al. 2020 rice leaf photos (CC BY 4.0, Mendeley 10.17632/fwcj7stb8r.2),
downloaded as parquet from Hugging Face: Project-AgML/rice_leaf_disease_classification_india -> data/new_raw/rice_india.

A folder of its own (not data/disease_ext) so the train/val/test splits of the 52 existing classes stay exactly as the
deployed model saw them: a rebuild of disease_ext would reshuffle them and leak old training photos into the test sets.
Adds Rice_bacterial_blight and Rice_brown_spot, plus more Rice_blast / Rice_tungro photos from the same camera, so the
model cannot learn "this photo style = blight or brown spot".

    python scripts/build_rice_sethy.py   -> data/disease_rice_sethy/{train,val,test}/<class>/ + sources.json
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
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.build_extended_dataset import MAX_SIDE, SETHY, assign_splits, fingerprints, groups, parquet_images, save  # noqa: E402

RAW = ROOT / "data" / "new_raw" / "rice_india"
OUT = ROOT / "data" / "disease_rice_sethy"


def main() -> int:
    files = sorted(RAW.rglob("*.parquet"))
    if not files:
        print(f"No parquet files in {RAW}: download Project-AgML/rice_leaf_disease_classification_india first")
        return 1
    shutil.rmtree(OUT, ignore_errors=True)
    by_class: dict[str, list[Image.Image]] = defaultdict(list)
    for f in files:
        for label, data in parquet_images(f):
            try:
                img = Image.open(io.BytesIO(data))
                img.load()
                img = img.convert("RGB")
                img.thumbnail((MAX_SIDE, MAX_SIDE))  # 1440 px originals: keep only the small copy in memory
            except Exception:  # noqa: BLE001 - unreadable photo: skip it, never invent data
                continue
            by_class[SETHY[label]].append(img)
    rng = random.Random(1337)
    counts: Counter = Counter()
    for cls, imgs in sorted(by_class.items()):
        grp = groups(np.stack([fingerprints(i) for i in imgs]))
        members = defaultdict(list)
        for i, g in enumerate(grp):
            members[g].append(i)
        member_list = list(members.values())
        for group, split in zip(member_list, assign_splits([len(m) for m in member_list], rng)):
            for i in group:  # near-duplicates (rotations/flips) stay in one split
                save(imgs[i], OUT / split / cls / f"rice_sethy_{i:05d}.jpg")
                counts[(cls, split)] += 1
        print(f"{cls:24s} {len(imgs):5d} photos, {len(members):5d} unique | train {counts[(cls, 'train')]} "
              f"val {counts[(cls, 'val')]} test {counts[(cls, 'test')]}", flush=True)
    classes = sorted({c for c, _ in counts})
    # A class missing from a split would make its test score meaningless
    assert all(counts[(c, s)] for c in classes for s in ("train", "val", "test")), counts
    (OUT / "sources.json").write_text(json.dumps({
        "classes": classes,
        "counts": {f"{c}/{s}": n for (c, s), n in sorted(counts.items())},
        "licences": {"rice_sethy": "CC BY 4.0 (Sethy et al. 2020, Mendeley 10.17632/fwcj7stb8r.2, "
                                   "via Hugging Face Project-AgML/rice_leaf_disease_classification_india)"},
    }, indent=1), encoding="utf-8")
    print("total", sum(counts.values()), "photos in", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
