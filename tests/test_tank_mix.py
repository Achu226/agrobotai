import pytest

from src import tank_mix
from tests.test_api_v1 import _register
from tests.test_farm_records import phone  # noqa: F401  (fixture)


@pytest.mark.parametrize("products, verdict, code", [
    (["Mancozeb 75% WP", "Imidacloprid 17.8% SL"], "no_known_clash", None),
    (["Bordeaux mixture 1%", "Chlorpyriphos 20% EC"], "do_not_mix", "alkaline"),
    (["Sulphur 80% WDG", "Neem oil 1500 ppm"], "do_not_mix", "sulphur_oil"),
    (["Trichoderma viride 1% WP", "Carbendazim 50% WP"], "do_not_mix", "fungal_bio_fungicide"),
    (["Bt (Dipel)", "Copper oxychloride 50% WP"], "do_not_mix", "bacterial_bio_copper"),
    (["Mancozeb 75% WP", "mancozeb 75% wp"], "do_not_mix", "same_ingredient"),
    (["Phorate 10% CG", "Mancozeb 75% WP"], "do_not_mix", "banned"),
    (["Mancozeb 75% WP", "Imidacloprid 17.8% SL", "Urea", "Sticker"], "careful", "too_many"),
    (["Mancozeb 75% WP", "Some tonic"], "careful", "unknown_form"),
])
def test_rules(products, verdict, code):
    out = tank_mix.check(products)
    assert out["verdict"] == verdict
    assert (out["problems"][0]["code"] if out["problems"] else None) == code


def test_mixing_order_follows_the_formulation():
    out = tank_mix.check(["Sticker", "Imidacloprid 17.8% SL", "Lambda-cyhalothrin 5% EC", "Azoxystrobin 23% SC",
                          "Mancozeb 75% WP"])
    assert [o["product"] for o in out["order"]] == ["Mancozeb 75% WP", "Azoxystrobin 23% SC",
                                                    "Lambda-cyhalothrin 5% EC", "Imidacloprid 17.8% SL", "Sticker"]


def test_no_partial_word_matches():
    assert tank_mix.check(["Sublime tonic SL", "Mancozeb 75% WP"])["verdict"] == "no_known_clash"


def test_endpoint(phone):  # noqa: F811
    me, _ = _register(phone, username="mix_farmer", location="Salem")
    ok = phone.post("/api/v1/tank-mix", headers=me, json={"products": ["Sulphur 80% WDG", "Neem oil"]})
    assert ok.status_code == 200 and ok.json()["verdict"] == "do_not_mix"
    assert phone.post("/api/v1/tank-mix", headers=me, json={"products": ["only one"]}).status_code == 422
    assert phone.post("/api/v1/tank-mix", headers=me, json={"products": ["a", "b", "c", "d", "e", "f"]}).status_code == 422
    assert phone.post("/api/v1/tank-mix", json={"products": ["a", "b"]}).status_code == 401


def test_form_typed_without_space():
    out = tank_mix.check(["Sulphur 80WDG", "Mancozeb 75%WP", "Imidacloprid 17.8SL"])
    assert out["verdict"] == "no_known_clash"
    assert [o["form"] for o in out["order"]] == ["dry powder or granules", "dry powder or granules", "solution"]
