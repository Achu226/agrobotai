"""
Builds data/disease/{train,val,test}/<class>/ for the original 15 classes (tomato, potato, bell pepper) from the
PlantVillage zip fetched by scripts/download_leaf_datasets.py (mohanty/PlantVillage, CC BY-SA 3.0; "color" photos only).
Rebuilds the folder train_models.py, train_field_model.py and train_extended_model.py read as "data/disease".
Split 70/15/15 per class with a fixed seed. PlantVillage has several photos of many leaves, so photos of one leaf
always stay in one split (leaf-map.json from the dataset's authors); otherwise test accuracy would be inflated.

    .venv\\Scripts\\python.exe scripts\\build_base_disease_dataset.py
"""
from __future__ import annotations

import json
import random
import re
import shutil
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

from huggingface_hub import hf_hub_download

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.build_extended_dataset import assign_splits  # noqa: E402

PV_ZIP = ROOT / "data" / "new_raw" / "plantvillage" / "data.zip"
OUT = ROOT / "data" / "disease"
BLOCK = 20  # consecutive file numbers kept together when the leaf is unknown
# PlantVillage folder -> class name used by the model (src/config.py _BASE_DISEASE_CLASSES)
MAP = {
    "Pepper,_bell___Bacterial_spot": "Pepper__bell___Bacterial_spot",
    "Pepper,_bell___healthy": "Pepper__bell___healthy",
    "Potato___Early_blight": "Potato___Early_blight",
    "Potato___Late_blight": "Potato___Late_blight",
    "Potato___healthy": "Potato___healthy",
    "Tomato___Bacterial_spot": "Tomato_Bacterial_spot",
    "Tomato___Early_blight": "Tomato_Early_blight",
    "Tomato___Late_blight": "Tomato_Late_blight",
    "Tomato___Leaf_Mold": "Tomato_Leaf_Mold",
    "Tomato___Septoria_leaf_spot": "Tomato_Septoria_leaf_spot",
    "Tomato___Spider_mites Two-spotted_spider_mite": "Tomato_Spider_mites_Two_spotted_spider_mite",
    "Tomato___Target_Spot": "Tomato__Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": "Tomato__Tomato_YellowLeaf__Curl_Virus",
    "Tomato___Tomato_mosaic_virus": "Tomato__Tomato_mosaic_virus",
    "Tomato___healthy": "Tomato_healthy",
}


def leaf_groups(names: list[str], leaf_map: dict[str, list[str]]) -> list[list[str]]:
    """Photos of one leaf together. shortcut: ~30% of photos are not in the map; those are grouped in blocks of
    neighbouring file numbers (one leaf is photographed in a row), so a leaf can still straddle a block border."""
    out: dict[tuple, list[str]] = defaultdict(list)
    for name in names:
        folder, stem = name.split("/")[-2], Path(name).stem.split("___")[-1].lower()
        leaf = next((v for v in leaf_map.get(stem, []) if v.startswith(f"{folder}:::")), None)
        number = re.search(r"(\d+)\D*$", stem)
        if leaf:
            key = ("leaf", leaf)
        elif number:
            key = ("block", stem[:number.start()], int(number[1]) // BLOCK)
        else:
            key = ("photo", name)
        out[key].append(name)
    return [out[k] for k in sorted(out, key=str)]


def main() -> int:
    leaf_map = json.loads(Path(hf_hub_download("mohanty/PlantVillage", "leaf_grouping/leaf-map.json", repo_type="dataset",
                                               local_dir=PV_ZIP.parent)).read_text(encoding="utf-8"))
    with zipfile.ZipFile(PV_ZIP) as z:
        by_class: dict[str, list[str]] = defaultdict(list)
        for name in z.namelist():
            parts = name.split("/")
            if len(parts) >= 3 and parts[-3] == "color" and parts[-2] in MAP and parts[-1]:
                by_class[MAP[parts[-2]]].append(name)
        missing = set(MAP.values()) - set(by_class)
        if missing:
            raise SystemExit(f"PlantVillage zip has no photos for: {sorted(missing)}")
        if OUT.exists():
            shutil.rmtree(OUT)
        rng = random.Random(2026)
        total = 0
        for cls, names in sorted(by_class.items()):
            groups = leaf_groups(sorted(names), leaf_map)
            splits: dict[str, list[str]] = {"train": [], "val": [], "test": []}
            for group, split in zip(groups, assign_splits([len(g) for g in groups], rng)):
                splits[split] += group
            assert sum(len(v) for v in splits.values()) == len(names) and all(splits.values())
            for split, members in splits.items():
                dest = OUT / split / cls
                dest.mkdir(parents=True, exist_ok=True)
                for i, n in enumerate(members):
                    (dest / f"pv_{i:05d}{Path(n).suffix.lower()}").write_bytes(z.read(n))
            total += len(names)
            print(f"{cls:45s} {len(groups):5d} groups | train {len(splits['train']):5d} val {len(splits['val']):4d} test {len(splits['test']):4d}")
    print("total", total, "photos in", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
