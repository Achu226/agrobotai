"""
Turns farmers' scans that an expert reviewed into training photos for the disease model.

    python scripts/export_reviewed_scans.py [path/to/scans.db]   (default: this laptop's outputs/scans.db)

  approved scan  -> the class the model said (the expert confirmed it)
  rejected scan  -> the expert's correct class (correct_label), skipped when none was chosen
Writes data/farmer_reviewed/{train,val,test}/<class>/farmer_<db>_<scan id>.jpg (split fixed by scan id: 70/15/15)
and is safe to run again. scripts/train_extended_model.py picks the folder up as field photos.
Only disease classes are exported; pest corrections are not (the pest model is trained separately).
For the Pi's scans, unpack its backup archive and pass that scans.db (photos must sit at the stored paths
or in a scan_images/ folder next to the db).
"""

from __future__ import annotations

import json
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from src.config import DISEASE_CLASSES  # noqa: E402

OUT = ROOT / "data" / "farmer_reviewed"


def split_of(scan_id: int) -> str:
    r = (
        scan_id * 2654435761
    ) % 100  # fixed per scan, so re-running never moves a photo between splits
    return "train" if r < 70 else "val" if r < 85 else "test"


def label_of(row: sqlite3.Row) -> str | None:
    if row["review_status"] == "rejected":
        return row["correct_label"]
    result = json.loads(row["result_json"] or "{}")
    disease = result.get("disease") or {}
    return (
        disease.get("label")
        if disease.get("state") in ("disease_detected", "no_disease_detected")
        else None
    )


def main(db: Path) -> int:
    known = set(DISEASE_CLASSES.values())
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("""SELECT id, review_status, correct_label, result_json, image_path FROM scans
                           WHERE review_status IN ('approved', 'rejected') AND image_path IS NOT NULL""").fetchall()
    written = skipped = 0
    for row in rows:
        label = label_of(row)
        src = Path(row["image_path"])
        if not src.exists():
            src = db.parent / "scan_images" / src.name
        if label not in known or not src.exists():
            skipped += 1
            continue
        dest = (
            OUT
            / split_of(row["id"])
            / label
            / f"farmer_{db.parent.name}_{row['id']}.jpg"
        )
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copy2(src, dest)
            written += 1
    print(
        f"{len(rows)} reviewed scans: {written} new training photos, {skipped} skipped (no class or photo) -> {OUT}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(
        main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "outputs" / "scans.db")
    )
