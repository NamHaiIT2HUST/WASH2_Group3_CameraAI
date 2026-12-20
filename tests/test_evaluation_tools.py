import json

import numpy as np
import pytest
from PIL import Image

from src.safesight.data import convert_sh17 as cs
from src.safesight.data.error_gallery import iou, match
from src.safesight.evaluate import pick_split, to_markdown

H = cs.SH17_NAMES.index


def test_map_labels_direct_and_derived_no_helmet():
    boxes = [
        (H("person"), 0.5, 0.5, 0.4, 0.9),
        (H("head"), 0.3, 0.1, 0.1, 0.1),      # có mũ đè lên → không sinh no_helmet
        (H("helmet"), 0.3, 0.09, 0.12, 0.1),
        (H("head"), 0.7, 0.1, 0.1, 0.1),      # không mũ → no_helmet
        (H("safety-vest"), 0.5, 0.5, 0.3, 0.3),
        (H("glasses"), 0.3, 0.1, 0.05, 0.02),  # bỏ qua
        (H("hands"), 0.6, 0.6, 0.05, 0.05),    # bỏ qua
    ]
    names = sorted(cs.CPPE_NAMES[c] for c, _ in cs.map_labels(boxes))
    assert names == ["Person", "helmet", "no_helmet", "vest"]
    no_helmet = [b for c, b in cs.map_labels(boxes) if cs.CPPE_NAMES[c] == "no_helmet"]
    assert no_helmet == [(0.7, 0.1, 0.1, 0.1)]


def test_covered_fraction():
    assert cs.covered_fraction((0.5, 0.5, 0.2, 0.2), (0.5, 0.5, 0.4, 0.4)) == pytest.approx(1.0)
    assert cs.covered_fraction((0.5, 0.5, 0.2, 0.2), (0.9, 0.9, 0.1, 0.1)) == 0.0


def test_photographer_split_keeps_groups_together_and_big_groups_in_train():
    groups = {f"p{i}": [f"p{i}_{k}" for k in range(2)] for i in range(50)}
    groups["big"] = [f"big_{k}" for k in range(30)]  # > 3% tổng ảnh → luôn ở train
    train, test = cs.photographer_split(groups, test_frac=0.2, seed=1)
    assert set(train).isdisjoint(test) and len(train) + len(test) == 130
    assert all(f"big_{k}" in train for k in range(30))
    for imgs in groups.values():
        assert set(imgs) <= set(train) or set(imgs) <= set(test)
    assert 0.18 <= len(test) / 130 <= 0.25


def test_convert_end_to_end(tmp_path):
    root, out = tmp_path / "sh17", tmp_path / "out"
    for d in ("images", "labels", "meta-data"):
        (root / d).mkdir(parents=True)
    for i in range(10):
        Image.fromarray(np.zeros((300, 400, 3), np.uint8)).save(root / "images" / f"img{i}.jpeg")
        (root / "labels" / f"img{i}.txt").write_text(f"{H('person')} 0.5 0.5 0.2 0.6\n{H('head')} 0.5 0.25 0.05 0.08\n")
        (root / "meta-data" / f"img{i}.json").write_text(json.dumps({"photographer_id": i // 2}))
    rep = cs.convert(root, out, max_side=200, test_frac=0.2, seed=0)
    assert rep["train"] + rep["test"] == 10 and rep["photographers"] == 5
    assert rep["instances"]["train"]["no_helmet"] == rep["train"]
    some = next((out / "images" / "train").glob("*.jpg"))
    with Image.open(some) as im:
        assert max(im.size) == 200 and not im.getexif()
    label = (out / "labels" / "train" / f"{some.stem}.txt").read_text().split()
    assert label[0] == str(cs.CPPE_NAMES.index("Person"))


def test_iou_and_match():
    assert iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert iou((0, 0, 10, 10), (20, 20, 30, 30)) == 0.0
    gts = [("helmet", (0, 0, 10, 10)), ("no_helmet", (50, 0, 60, 10)), ("Person", (100, 0, 140, 90))]
    preds = [("helmet", 0.9, (0, 0, 10, 10)),          # đúng
             ("helmet", 0.8, (50, 0, 60, 10)),         # nhầm lớp no_helmet → helmet
             ("vest", 0.7, (200, 200, 220, 220))]      # báo nhầm
    kinds = sorted((e.kind, e.gt, e.pred) for e in match(gts, preds))
    assert kinds == [("báo nhầm", None, "vest"), ("bỏ sót", "Person", None), ("nhầm lớp", "no_helmet", "helmet")]


def test_evaluate_markdown_and_split(tmp_path):
    y = tmp_path / "d.yaml"
    y.write_text("path: x\ntrain: a\nval: b\n")
    assert pick_split(y) == "val"
    y.write_text("path: x\ntrain: a\nval: b\ntest: b\n")
    assert pick_split(y) == "test"
    row = {"Class": "helmet", "Images": 5, "Instances": 7, "Box-P": 0.9, "Box-R": 0.8, "mAP50": 0.85, "mAP50-95": 0.6}
    res = [{"weights": "m/v0.1-n.pt", "data": "configs/data/sh17-cppe.yaml", "split": "test",
            "overall": {"Box-P": 0.9, "Box-R": 0.8, "mAP50": 0.85, "mAP50-95": 0.6},
            "classes": [row], "speed_ms": {"inference": 5.0}}]
    md = to_markdown(res)
    assert "### sh17-cppe (split `test`)" in md and "| `helmet` | 5 / 7 | 0.900 | 0.800 | 0.850 | 0.600 |" in md


def test_annotate_all_error_kinds():
    from src.safesight.data.error_gallery import Error, annotate, error_label

    errors = [Error("bỏ sót", "no_helmet", None, None, (5, 5, 20, 20)),
              Error("báo nhầm", None, "vest", 0.61, (30, 30, 60, 60)),
              Error("nhầm lớp", "no_helmet", "helmet", 0.72, (70, 5, 90, 20))]
    assert [error_label(e) for e in errors] == ["bỏ sót no_helmet", "báo nhầm vest 0.61", "no_helmet → helmet 0.72"]
    img = annotate(np.zeros((100, 120, 3), np.uint8), [("Person", (0, 0, 40, 90))], errors)
    assert img.shape == (100, 120, 3) and img.any()


def test_gallery_helpers(tmp_path):
    from src.safesight.data.error_gallery import Error, keep_for_ranking, labeled_classes, save_crops

    (tmp_path / "a.txt").write_text("0 0.5 0.5 0.1 0.1\n2 0.2 0.2 0.1 0.1\n")
    (tmp_path / "b.txt").write_text("")
    assert labeled_classes(tmp_path, ["helmet", "gloves", "vest"]) == {"helmet", "vest"}
    assert keep_for_ranking(Error("bỏ sót", "Person", None, None, (0, 0, 30, 60)), 24)
    assert not keep_for_ranking(Error("bỏ sót", "Person", None, None, (0, 0, 10, 60)), 24)
    img = np.full((200, 200, 3), 128, np.uint8)
    errs = [Error("báo nhầm", None, "helmet", 0.8, (50, 50, 80, 80)), Error("bỏ sót", "vest", None, None, (10, 10, 40, 40))]
    out = tmp_path / "crops"
    out.mkdir()
    from pathlib import Path
    assert save_crops(img, Path("x.jpg"), errs, "helmet", out, 0) == 1
    assert len(list(out.glob("*.jpg"))) == 1


def test_run_metrics_flattens_overall_and_classes():
    from src.safesight.evaluate import run_metrics

    r = {"overall": {"Box-P": 0.9, "Box-R": 0.8, "mAP50": 0.7, "mAP50-95": 0.5},
         "classes": [{"Class": "Person", "mAP50": 0.95, "Box-R": 0.9}], "speed_ms": {"inference": 6.1}}
    m = run_metrics(r)
    assert m["mAP50_95"] == 0.5 and m["box_P"] == 0.9 and m["person_mAP50"] == 0.95 and m["inference_ms"] == 6.1
