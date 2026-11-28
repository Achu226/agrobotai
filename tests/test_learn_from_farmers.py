"""Expert reviews become training photos: approved = the model's class, rejected = the expert's correct class."""
from fastapi.testclient import TestClient

import server
from scripts import export_reviewed_scans
from src import config
from tests.conftest import LAN_PHONE
from tests.test_api_v1 import _admin_headers, _analyze, _install_both, _register


def test_reviewed_scans_export_with_the_right_class(tmp_path, monkeypatch):
    _install_both()
    phone = TestClient(server.app, client=LAN_PHONE)
    me, _ = _register(phone, username="learn_farmer")
    admin = _admin_headers(phone)
    ok_id, wrong_id, open_id = (_analyze(phone, me).json()["scan"]["id"] for _ in range(3))
    phone.post(f"/api/v1/scans/{ok_id}/review", headers=admin, json={"decision": "approved"})
    assert phone.post(f"/api/v1/scans/{wrong_id}/review", headers=admin,
                      json={"decision": "rejected", "correct_label": "Not_a_class"}).status_code == 422
    res = phone.post(f"/api/v1/scans/{wrong_id}/review", headers=admin,
                     json={"decision": "rejected", "comment": "late blight", "correct_label": "Tomato_Late_blight"})
    assert res.json()["scan"]["correct_label"] == "Tomato_Late_blight"

    monkeypatch.setattr(export_reviewed_scans, "OUT", tmp_path / "out")
    export_reviewed_scans.main(config.DB_PATH)
    got = sorted(p.relative_to(tmp_path / "out").parts[1:] for p in (tmp_path / "out").rglob("*.jpg"))
    model_label = phone.get(f"/api/v1/scans/{ok_id}", headers=me).json()["scan"]["result"]["disease"]["label"]
    assert sorted(got) == sorted([(model_label, f"farmer_{config.DB_PATH.parent.name}_{ok_id}.jpg"),
                                  ("Tomato_Late_blight", f"farmer_{config.DB_PATH.parent.name}_{wrong_id}.jpg")])
    export_reviewed_scans.main(config.DB_PATH)  # running again adds nothing
    assert len(list((tmp_path / "out").rglob("*.jpg"))) == 2
    assert open_id not in (ok_id, wrong_id)


def test_admin_accuracy_from_reviews():
    _install_both()
    phone = TestClient(server.app, client=LAN_PHONE)
    me, _ = _register(phone, username="acc_farmer")
    admin = _admin_headers(phone)
    ids = [_analyze(phone, me).json()["scan"]["id"] for _ in range(3)]
    phone.post(f"/api/v1/scans/{ids[0]}/review", headers=admin, json={"decision": "approved"})
    phone.post(f"/api/v1/scans/{ids[1]}/review", headers=admin, json={"decision": "approved"})
    phone.post(f"/api/v1/scans/{ids[2]}/review", headers=admin, json={"decision": "rejected", "correct_label": "Tomato_Late_blight"})
    body = phone.get("/api/v1/admin/accuracy", headers=admin).json()
    assert body["reviewed"] == 3 and body["accuracy_pct"] == 66.7
    assert body["by_answer"][0]["really"] == {"Tomato_Late_blight": 1}
    assert phone.get("/api/v1/admin/accuracy", headers=me).status_code == 403
