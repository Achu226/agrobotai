"""Reads a photo of a Soil Health Card with the local vision model (gemma3:4b in Ollama, already used for advice).

Returns only numbers the model says are printed on the card, checked against possible ranges; anything unreadable
is None. The app and website fill the fertilizer calculator with them and ask the farmer to check them against the
card before calculating, because a vision model can misread a photo.
"""

from __future__ import annotations

import base64
import io
import json

from src import config
from src.farm_advisor import AdvisorUnavailable, _ollama_url

# Only the recommended dose is asked for: on a test card gemma3:4b read it right every time, but swapped the
# soil-test P and K rows, so soil-test values are not returned.
PROMPT = (
    "This is a photo of an Indian Soil Health Card. Find its FERTILIZER RECOMMENDATION and read ONLY numbers printed "
    "there. Reply with JSON:\n"
    '{"is_soil_card": true/false, "recommended": {"n": recommended N dose, "p2o5": recommended P2O5 dose, '
    '"k2o": recommended K2O dose, "per": "acre" or "hectare"}, "crop": crop name if printed}\n'
    "Use null for anything not printed or not readable. Never guess or calculate a value."
)
TITLE_WORDS = ("soil", "மண்", "मृदा", "मिट्टी")
NOT_A_CARD = {"is_soil_card": False, "recommended": {"n": None, "p2o5": None, "k2o": None, "per": None}}
# Asked first, without saying what the photo should be: gemma3 invented a soil card with numbers for a leaf,
# an electricity bill and blank paper when the question itself said "this is a Soil Health Card".
CHECK_PROMPT = ('What does this image show? Reply with JSON: {"what": one short sentence, '
                '"heading": the largest printed heading copied exactly, or "" if there is no printed text}')

RANGES = {
    "n": (0, 2000),
    "p": (0, 500),
    "k": (0, 3000),
    "ph": (0, 14),
    "ec": (0, 20),
    "oc": (0, 10),
    "p2o5": (0, 500),
    "k2o": (0, 500),
}


def _num(v, key: str) -> float | None:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    lo, hi = RANGES[key]
    return x if lo <= x <= hi else None


def clean(raw: dict) -> dict:
    """Model JSON -> checked values (out-of-range or non-numeric = None)."""
    rec = raw.get("recommended") if isinstance(raw.get("recommended"), dict) else {}
    per = rec.get("per") if rec.get("per") in ("acre", "hectare") else None
    return {
        "is_soil_card": raw.get("is_soil_card") is True,
        "recommended": {
            "n": _num(rec.get("n"), "n"),
            "p2o5": _num(rec.get("p2o5"), "p2o5"),
            "k2o": _num(rec.get("k2o"), "k2o"),
            "per": per,
        },
        "crop": raw.get("crop") if isinstance(raw.get("crop"), str) else None,
    }


def _ask(prompt: str, jpeg_b64: str, model: str) -> dict:
    import httpx

    try:
        res = httpx.post(f"{_ollama_url()}/api/chat", timeout=httpx.Timeout(180, connect=3), json={
            "model": model, "stream": False, "format": "json", "keep_alive": "24h",
            "options": {"temperature": 0, "num_ctx": 4096},
            "messages": [{"role": "user", "content": prompt, "images": [jpeg_b64]}],
        })
    except httpx.HTTPError as exc:
        raise AdvisorUnavailable(f"Local AI (Ollama) is not reachable: {exc}") from exc
    if res.status_code >= 400:
        raise AdvisorUnavailable(f"Local AI error {res.status_code}: {res.text[:200]}")
    try:
        raw = json.loads((res.json().get("message") or {}).get("content") or "{}")
    except ValueError:
        return {}
    return raw if isinstance(raw, dict) else {}


def read(image_rgb) -> dict:
    """Image (numpy RGB) -> cleaned card values + the model name. Raises AdvisorUnavailable when Ollama is off."""
    from PIL import Image

    img = Image.fromarray(image_rgb)
    img.thumbnail((1600, 1600))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=90)
    jpeg = base64.b64encode(buf.getvalue()).decode()
    model = config.ADVISOR_MODEL or "gemma3:4b"
    seen = _ask(CHECK_PROMPT, jpeg, model)
    heading = f"{seen.get('heading') or ''} {seen.get('what') or ''}".casefold()
    if not any(w in heading for w in TITLE_WORDS):
        return NOT_A_CARD | {"crop": None, "model": model, "seen": str(seen.get("what") or "")[:200]}
    return clean(_ask(PROMPT, jpeg, model)) | {"model": model}


if __name__ == "__main__":
    c = clean(
        {
            "is_soil_card": True,
            "recommended": {"n": 120, "p2o5": "60", "k2o": "abc", "per": "hectare"},
        }
    )
    assert (
        c["recommended"] == {"n": 120, "p2o5": 60, "k2o": None, "per": "hectare"}
        and "soil_test" not in c
    )
    assert clean({"is_soil_card": "yes"})["is_soil_card"] is False
    print("ok")
