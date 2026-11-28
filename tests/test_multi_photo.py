"""3-photo scan: extra leaves are checked like the first and averaged for the disease decision."""
import numpy as np
from fastapi.testclient import TestClient

import server
from tests.conftest import LAN_PHONE, jpeg_bytes, leaf_image
from tests.test_api_v1 import _install_both, _register


def _post(client, headers, *imgs):
    files = {"file": ("a.jpg", jpeg_bytes(imgs[0]), "image/jpeg")}
    files |= {f"file{n}": (f"{n}.jpg", jpeg_bytes(img), "image/jpeg") for n, img in enumerate(imgs[1:], start=2)}
    return client.post("/api/v1/analyze", headers=headers, files=files, data={"include_advice": "false"})


def test_three_photos_make_one_scan():
    _install_both()
    phone = TestClient(server.app, client=LAN_PHONE)
    me, _ = _register(phone, username="three_photos")
    res = _post(phone, me, leaf_image(1), leaf_image(2), leaf_image(3))
    assert res.status_code == 200
    disease = res.json()["scan"]["result"]["disease"]
    assert disease["photos"] == 3 and disease["state"] == "disease_detected"
    assert len(phone.get("/api/v1/scans", headers=me).json()["scans"]) == 1
    single = _post(phone, me, leaf_image(4)).json()["scan"]["result"]["disease"]
    assert "photos" not in single                                   # one photo: unchanged response


def test_bad_extra_photo_is_refused_with_its_number():
    _install_both()
    phone = TestClient(server.app, client=LAN_PHONE)
    me, _ = _register(phone, username="bad_second")
    res = _post(phone, me, leaf_image(1), np.full((256, 256, 3), 128, np.uint8))
    assert res.status_code == 422 and "Photo 2" in res.text
    assert phone.get("/api/v1/scans", headers=me).json()["scans"] == []


def test_result_has_a_spoken_summary_in_tamil():
    _install_both()
    phone = TestClient(server.app, client=LAN_PHONE)
    me, _ = _register(phone, username="spoken_ta")
    files = {"file": ("a.jpg", jpeg_bytes(leaf_image(1)), "image/jpeg")}
    spoken = phone.post("/api/v1/analyze", headers=me, files=files,
                        data={"include_advice": "false", "language": "ta"}).json()["scan"]["result"]["spoken"]
    assert spoken["language"] == "ta" and spoken["text"].startswith("தக்காளி முன்பருவ இலைக்கருகல் கண்டறியப்பட்டது")


def test_washed_out_photo_gets_no_confident_diagnosis():
    _install_both()
    phone = TestClient(server.app, client=LAN_PHONE)
    me, _ = _register(phone, username="too_bright")
    img = leaf_image(1).astype(np.int32) * 4
    img[..., 1] = 255  # green channel blown out everywhere
    files = {"file": ("a.jpg", jpeg_bytes(np.clip(img, 0, 255).astype(np.uint8)), "image/jpeg")}
    res = phone.post("/api/v1/analyze", headers=me, files=files, data={"include_advice": "false"})
    if res.status_code == 200:  # passed the quality gate: must not be a confident diagnosis
        d = res.json()["scan"]["result"]["disease"]
        assert d["state"] == "uncertain" and any("too bright" in r for r in d["uncertainty_reasons"])
    else:
        assert res.status_code == 422


def test_slightly_soft_photo_checks_pests_but_gives_no_leaf_diagnosis(monkeypatch):
    from src import inference_service

    real = inference_service.check_image_quality

    def soft(img, sharp=10.0):
        q = real(img)
        return q | {"ok": False, "issues": [{"code": "blurry", "message": "Photo is blurry."}],
                    "metrics": q["metrics"] | {"sharpness": sharp}}

    _install_both()
    phone = TestClient(server.app, client=LAN_PHONE)
    me, _ = _register(phone, username="soft_photo")
    files = {"file": ("a.jpg", jpeg_bytes(leaf_image(1)), "image/jpeg")}
    monkeypatch.setattr(inference_service, "check_image_quality", soft)
    d = phone.post("/api/v1/analyze", headers=me, files=files, data={"include_advice": "false"}).json()["scan"]["result"]["disease"]
    assert d["state"] == "uncertain" and any("slightly blurry" in r for r in d["uncertainty_reasons"])
    monkeypatch.setattr(inference_service, "check_image_quality", lambda img: soft(img, sharp=2.0))
    files = {"file": ("b.jpg", jpeg_bytes(leaf_image(2)), "image/jpeg")}
    assert phone.post("/api/v1/analyze", headers=me, files=files, data={"include_advice": "false"}).status_code == 422
