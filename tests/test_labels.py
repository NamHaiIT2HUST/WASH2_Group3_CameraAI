"""Test công cụ export YOLO-seg và đo đồng thuận giữa người gán."""

import csv
import json

import cv2
import numpy as np
import pytest

from src import labels as lb

H, W = 100, 200


def write_labelme(path, polys, flags=None, label="polyp"):
    shapes = [{"label": label, "points": p, "shape_type": "polygon", "flags": {}} for p in polys]
    path.write_text(json.dumps({"shapes": shapes, "imageHeight": H, "imageWidth": W, "imagePath": path.stem + ".jpg",
                                "imageData": None, "flags": flags or {}}), encoding="utf-8")


SQUARE = [[50, 20], [90, 20], [90, 60], [50, 60]]          # 40x40 trong ảnh 200x100
SHIFTED = [[70, 20], [110, 20], [110, 60], [70, 60]]       # lệch 20px → IoU = 800/2400 = 1/3


def test_yolo_line_is_normalized_polygon():
    line = lb.to_yolo_lines([np.array(SQUARE, float)], W, H)[0].split()
    assert line[0] == "0"
    coords = np.array(line[1:], float).reshape(-1, 2)
    assert np.allclose(coords[0], [50 / W, 20 / H])
    assert coords.min() >= 0 and coords.max() <= 1


def test_export_writes_labels_manifest_and_skips_bad_images(tmp_path):
    src = tmp_path / "pass1"
    src.mkdir()
    write_labelme(src / "a.json", [SQUARE, SHIFTED], flags={"difficult": True})
    write_labelme(src / "neg.json", [])
    write_labelme(src / "blur.json", [SQUARE], flags={"bad_image": True})
    write_labelme(src / "other.json", [SQUARE], label="instrument")

    stats = lb.export_yolo(src, tmp_path / "out")

    assert stats == {"exported": 3, "skipped": 1, "polygons": 2}
    assert len((tmp_path / "out/labels/a.txt").read_text().splitlines()) == 2
    assert (tmp_path / "out/labels/neg.txt").read_text() == ""
    assert (tmp_path / "out/labels/other.txt").read_text() == ""  # nhãn không phải polyp bị bỏ
    assert not (tmp_path / "out/labels/blur.txt").exists()
    with open(tmp_path / "out/manifest.csv", encoding="utf-8") as f:
        rows = {r["file"]: r for r in csv.DictReader(f)}
    assert rows["a"]["difficult"] == "1"


def test_iou_dice_known_values():
    a = lb.polygons_to_mask(H, W, [np.array(SQUARE, float)])
    b = lb.polygons_to_mask(H, W, [np.array(SHIFTED, float)])
    iou, dice = lb.iou_dice(a, b)
    assert iou == pytest.approx(1 / 3, abs=0.03)
    assert dice == pytest.approx(0.5, abs=0.03)
    assert lb.iou_dice(a, a) == (1.0, 1.0)
    empty = np.zeros_like(a)
    assert lb.iou_dice(empty, empty) == (1.0, 1.0)
    assert lb.iou_dice(a, empty)[0] == 0.0


def test_agreement_json_vs_expert_png_masks(tmp_path):
    ann, exp = tmp_path / "ann", tmp_path / "expert"
    ann.mkdir()
    exp.mkdir()
    write_labelme(ann / "img1.json", [SQUARE])
    write_labelme(ann / "img2.json", [SHIFTED])
    write_labelme(ann / "img3.json", [SQUARE])  # không có mask chuyên gia → không tính
    for name in ("img1", "img2"):
        m = lb.polygons_to_mask(H, W, [np.array(SQUARE, float)]).astype(np.uint8) * 255
        cv2.imwrite(str(exp / f"{name}.png"), m)

    s = lb.agreement(ann, exp, tmp_path / "agree.csv")

    assert s["pairs"] == 2 and s["only_in_a"] == 1
    assert s["below_0_5"] == ["img2"]
    assert s["mean_iou"] == pytest.approx((1 + 1 / 3) / 2, abs=0.03)
    assert (tmp_path / "agree.csv").read_text(encoding="utf-8").splitlines()[1].startswith("img2")


def test_sample_shuffles_and_pairs_back(tmp_path):
    imgs = tmp_path / "images"
    imgs.mkdir()
    for i in range(10):
        cv2.imwrite(str(imgs / f"im{i}.png"), np.zeros((4, 4), np.uint8))
    chosen = lb.sample_for_relabel(imgs, tmp_path / "pass2", n=4, seed=7)
    again = lb.sample_for_relabel(imgs, tmp_path / "pass2b", n=4, seed=7)
    copies = sorted((tmp_path / "pass2").iterdir())
    assert chosen == again and len(copies) == 4
    assert [lb.stem_key(p) for p in copies] == chosen
