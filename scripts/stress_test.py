"""
Real-world test of a running AGROBOTAI server (laptop or Pi): many phones at once and the bad inputs real farmers send.

    python scripts/stress_test.py http://127.0.0.1:8000 [phones=10] [scans per phone=3]

Creates throw-away accounts named webtest_* (delete them afterwards with the admin page or the cleanup script).
Every check prints OK/FAIL; the exit code is the number of failures.
  1. N phones scan real held-out leaf photos at the same time: no errors, p50/p95 time
  2. bad photos (blurry, dark, over-exposed, no leaf, not an image, empty, too big) get a clear 4xx, never a 500
  3. a retried upload with the same request id returns the same scan (no duplicate)
  4. no login = 401; another farmer's scan = 404
"""

from __future__ import annotations

import io
import random
import secrets
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
PHOTOS = sorted((ROOT / "data/plantdoc_v2/test").rglob("*.jpg")) + sorted(
    (ROOT / "data/disease/test").rglob("*.JPG")
)
failures = 0


def check(ok: bool, what: str, detail: str = "") -> None:
    global failures
    failures += not ok
    print(
        f"[{'OK' if ok else 'FAIL'}] {what}{' - ' + detail if detail else ''}",
        flush=True,
    )


def account(base: str) -> dict:
    name = "webtest_" + secrets.token_hex(4)
    r = requests.post(
        f"{base}/api/v1/auth/register",
        json={"username": name, "password": secrets.token_urlsafe(12)},
        timeout=30,
    )
    r.raise_for_status()
    return {"Authorization": "Bearer " + r.json()["token"]}


def jpeg(img: Image.Image, quality: int = 90) -> bytes:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=quality)
    return buf.getvalue()


def scan(
    base: str, h: dict, data: bytes, request_id: str = "", name: str = "leaf.jpg"
) -> tuple[int, dict, float]:
    t = time.perf_counter()
    r = requests.post(
        f"{base}/api/v1/analyze",
        headers=h,
        files={"file": (name, data, "image/jpeg")},
        data={"include_advice": "false", "client_request_id": request_id},
        timeout=300,
    )
    try:
        body = r.json()
    except ValueError:
        body = {"raw": r.text[:200]}
    return r.status_code, body, time.perf_counter() - t


def main(base: str, phones: int, per_phone: int) -> int:
    rng = random.Random(1)
    check(bool(PHOTOS), "held-out photos found", f"{len(PHOTOS)}")
    heads = [account(base) for _ in range(phones)]

    # 1. many phones at once
    jobs = [
        (h, rng.choice(PHOTOS).read_bytes()) for h in heads for _ in range(per_phone)
    ]
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=phones) as pool:
        results = list(pool.map(lambda j: scan(base, *j), jobs))
    times = sorted(t for _, _, t in results)
    codes = [c for c, _, _ in results]
    server_errors = [b for c, b, _ in results if c >= 500]
    check(
        not server_errors,
        f"{len(jobs)} scans from {phones} phones at once",
        f"HTTP codes {sorted(set(codes))}"
        + (f", first error {server_errors[0]}" if server_errors else ""),
    )
    print(
        f"      wall {time.perf_counter() - started:.1f}s | per scan p50 {statistics.median(times):.1f}s "
        f"p95 {times[int(0.95 * (len(times) - 1))]:.1f}s max {times[-1]:.1f}s",
        flush=True,
    )

    # 2. bad photos
    h = heads[0]
    leaf = Image.open(rng.choice(PHOTOS)).convert("RGB")
    noise = Image.fromarray(
        np.random.default_rng(0).integers(0, 255, (480, 640, 3), dtype=np.uint8)
    )
    bad = {
        "very blurry": jpeg(leaf.filter(ImageFilter.GaussianBlur(12))),
        "very dark": jpeg(leaf.point(lambda v: v // 12)),
        "over-exposed": jpeg(leaf.point(lambda v: min(255, v * 4))),
        "no leaf (noise)": jpeg(noise),
        "grey wall": jpeg(Image.new("RGB", (640, 480), (128, 128, 128))),
        "not an image": b"%PDF-1.4 not a photo",
        "empty file": b"",
        "too big (12 MB)": b"\xff\xd8" + secrets.token_bytes(12 * 1024 * 1024),
    }
    for what, data in bad.items():
        code, body, _ = scan(base, h, data)
        detail = (
            body.get("detail")
            if isinstance(body.get("detail"), str)
            else (body.get("detail") or body.get("error") or {})
        )
        msg = (
            detail
            if isinstance(detail, str)
            else detail.get("code", "")
            if isinstance(detail, dict)
            else str(detail)[:80]
        )
        # Refused, or accepted but answered "not sure": never a confident diagnosis of an unusable photo
        state = (
            (body.get("scan") or {}).get("result", {}).get("summary", {}).get("state")
            if code == 200
            else None
        )
        check(
            400 <= code < 500 or state == "uncertain",
            f"bad photo: {what}",
            f"HTTP {code} {msg or state}",
        )

    # 3. retry with the same request id
    rid = "stress-" + secrets.token_hex(6)
    photo = rng.choice(PHOTOS).read_bytes()
    first, second = scan(base, h, photo, rid), scan(base, h, photo, rid)
    same = (
        first[0] == 200
        and second[0] == 200
        and first[1]["scan"]["id"] == second[1]["scan"]["id"]
    )
    check(
        same and second[1].get("duplicate") is True, "retried upload is not saved twice"
    )

    # 4. access control
    check(
        requests.post(
            f"{base}/api/v1/analyze",
            files={"file": ("a.jpg", photo, "image/jpeg")},
            timeout=60,
        ).status_code
        == 401,
        "scan without login refused",
    )
    other = [
        b
        for c, b, _ in results
        if c == 200
        and b["scan"]["user_id"] != results[0][1].get("scan", {}).get("user_id")
    ]
    if other:
        check(
            requests.get(
                f"{base}/api/v1/scans/{other[0]['scan']['id']}",
                headers=heads[0],
                timeout=30,
            ).status_code
            == 404,
            "another farmer's scan is hidden",
        )
    print(
        f"{failures} failure(s). Test accounts start with webtest_ - delete them afterwards."
    )
    return failures


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(
        main(
            a[0].rstrip("/"),
            int(a[1]) if len(a) > 1 else 10,
            int(a[2]) if len(a) > 2 else 3,
        )
    )
