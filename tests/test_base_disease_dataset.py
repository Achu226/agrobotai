from scripts.build_base_disease_dataset import leaf_groups


def test_photos_of_one_leaf_stay_together():
    leaf_map = {"rs_a 1": ["Potato___healthy:::7.0"], "rs_a 900": ["Potato___healthy:::7.0"],
                "rs_a 2": ["Tomato___healthy:::7.0"]}  # another crop's leaf 7 is not this leaf
    names = [f"raw/color/Potato___healthy/u{i}___RS_A {n}.JPG" for i, n in enumerate((1, 900, 2, 3, 45))]
    groups = [sorted(n.split("___")[-1] for n in g) for g in leaf_groups(names, leaf_map)]
    assert sorted(groups) == [["RS_A 1.JPG", "RS_A 900.JPG"], ["RS_A 2.JPG", "RS_A 3.JPG"], ["RS_A 45.JPG"]]
