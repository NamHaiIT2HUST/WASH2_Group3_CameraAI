import numpy as np

def test_make_dark_helmets(tmp_path):
    import cv2

    from src.safesight.data.make_dark_helmets import build, top_brightness

    for split in ("train", "val"):
        for cls, val in (("helmet", 230), ("no_helmet", 150)):
            d = tmp_path / "src" / split / cls
            d.mkdir(parents=True)
            for i in range(4):
                cv2.imwrite(str(d / f"{cls}{i}.jpg"), np.full((128, 128, 3), val, np.uint8))
    cv2.imwrite(str(tmp_path / "src/train/helmet/black.jpg"), np.full((128, 128, 3), 40, np.uint8))
    r = build(tmp_path / "src", tmp_path / "v3", repeat=2, n_darken=2)
    assert r["dark"] == 1 and r["darkened"] == {"helmet": 2, "no_helmet": 2}
    out = tmp_path / "v3"
    assert len(list((out / "train/helmet").glob("dark-*.jpg"))) == 2
    assert len(list((out / "val/helmet").glob("*.jpg"))) == 4            # val không đổi
    img = cv2.imread(str(next((out / "train/no_helmet").glob("darkened-*.jpg"))))
    assert top_brightness(img) < 150
