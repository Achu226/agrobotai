"""
Can the local vision AI (Ollama gemma3:4b) name the plant of a leaf photo? Measured on held-out photos.

    python scripts/eval_plant_id_llm.py [per_class=4]

Sets: PlantDoc field test (our 16 crops, photographed outdoors) and the garden test (rose, hibiscus,
money plant, marigold: plants our disease model was never trained on). For each photo the model gets one
neutral question and must answer with a plant name; the answer counts as right when it contains the
true plant's name or a listed synonym. Prints per-set accuracy and a JSON summary on the last line.
"""

import base64
import io
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

from src.soil_card import _ask  # noqa: E402

PROMPT = (
    "Look at the leaf in this photo. Which plant is it from? Reply with JSON: "
    '{"plant": common English name of the plant, or "unknown" if you cannot tell}'
)
SYNONYMS = {  # true plant -> words that count as right
    "apple": ["apple"],
    "blueberry": ["blueberry"],
    "cherry": ["cherry"],
    "grape": ["grape", "vine"],
    "maize": ["maize", "corn"],
    "peach": ["peach"],
    "pepper": ["pepper", "capsicum", "chili", "chilli"],
    "potato": ["potato"],
    "raspberry": ["raspberry"],
    "soybean": ["soybean", "soy bean", "soya"],
    "squash": ["squash", "pumpkin", "zucchini", "cucurbit"],
    "strawberry": ["strawberry"],
    "tomato": ["tomato"],
    "hibiscus": ["hibiscus"],
    "marigold": ["marigold", "tagetes"],
    "money_plant": ["money plant", "pothos", "devil's ivy"],
    "rose": ["rose"],
}
SETS = {
    "field photos (PlantDoc)": ROOT / "data/plantdoc_v2/test",
    "garden (never trained)": ROOT / "data/disease_garden/test",
}


def plant_of(folder: str) -> str:
    name = folder.lower().replace("pepper__bell", "pepper")
    return "money_plant" if name.startswith("money_plant") else name.split("_")[0]


def jpeg_b64(path: Path) -> str:
    img = Image.open(path).convert("RGB")
    img.thumbnail((896, 896))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode()


def right(answer: str, plant: str) -> bool:
    return any(w in answer.lower() for w in SYNONYMS[plant])


def main(per_class: int = 4) -> dict:
    summary = {}
    for set_name, root in SETS.items():
        n = ok = unknown = 0
        for cls in sorted(p for p in root.iterdir() if p.is_dir()):
            plant = plant_of(cls.name)
            photos = sorted(cls.iterdir())
            for path in random.Random(cls.name).sample(
                photos, min(per_class, len(photos))
            ):
                answer = str(
                    _ask(PROMPT, jpeg_b64(path), "gemma3:4b").get("plant", "")
                ).strip()
                n += 1
                unknown += answer.lower() in ("", "unknown")
                ok += right(answer, plant)
        summary[set_name] = {
            "photos": n,
            "right_pct": round(100 * ok / n, 1),
            "unknown_pct": round(100 * unknown / n, 1),
        }
        print(set_name, summary[set_name], flush=True)
    return summary


if __name__ == "__main__":
    assert (
        plant_of("Pepper__bell___healthy") == "pepper"
        and plant_of("Money_plant_healthy") == "money_plant"
    )
    assert right("Bell pepper", "pepper") and not right("tomato", "potato")
    print(json.dumps(main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)))
