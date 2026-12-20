import numpy as np
import pytest
from PIL import Image

from src.safesight.data import make_head_crops as mhc
from src.safesight.eval_head import counts_for, detector_says_helmet, summarize, threshold_sweep, to_markdown
from src.safesight.head_check import (
    HeadCheck,
    HeadClassifier,
    HeadVoter,
    apply_verdicts,
    detector_verdict,
    estimate_head_box,
    fuse,
    head_box_for,
    square_crop,
)
from src.safesight.rules import Detection
from src.safesight.stats import bootstrap_ci, ratio

PERSON = Detection("person", 0.9, (100, 50, 200, 450), track_id=3)


class FakeProbs:
    def __init__(self, p_helmet):
        self.data = np.array([p_helmet, 1 - p_helmet])  # thứ tự lớp: helmet, no_helmet


class FakeClsModel:
    names = {0: "helmet", 1: "no_helmet"}

    def __init__(self, probs):
        self.probs, self.calls = list(probs), 0

    def predict(self, crops, **kw):
        out = []
        for c in crops:
            assert c.shape == (128, 128, 3)
            out.append(type("R", (), {"probs": FakeProbs(self.probs[self.calls % len(self.probs)])})())
            self.calls += 1
        return out


def test_estimate_head_box_is_square_on_top():
    x1, y1, x2, y2 = estimate_head_box(PERSON.box)
    assert y1 == 50 and abs((x2 - x1) - (y2 - y1)) < 1e-9 and x1 >= 100 and x2 <= 200


def test_head_box_prefers_detector_box_in_head_region():
    helmet = Detection("helmet", 0.8, (130, 50, 170, 90))
    vest = Detection("vest", 0.9, (110, 150, 190, 300))
    assert head_box_for(PERSON, [vest, helmet]) == (helmet.box, True)
    box, from_det = head_box_for(PERSON, [vest])
    assert not from_det and box == estimate_head_box(PERSON.box)


def test_square_crop_pads_outside_image():
    img = np.arange(100 * 80 * 3, dtype=np.uint8).reshape(100, 80, 3)
    assert square_crop(img, (10, 10, 30, 40), size=64).shape == (64, 64, 3)
    assert square_crop(img, (-20, -20, 10, 10), size=32).shape == (32, 32, 3)  # tràn mép


def test_voter_averages_per_track_and_forgets():
    v = HeadVoter(window=3, forget_after=2)
    assert v.vote(1, 0.9) == pytest.approx(0.9)
    assert v.vote(1, 0.3) == pytest.approx(0.6)
    assert v.vote(2, 0.1) == pytest.approx(0.1)
    assert v.vote(None, 0.7) == 0.7
    for _ in range(3):
        v.tick()
    assert v.vote(1, 0.2) == pytest.approx(0.2)  # track cũ đã bị quên


def test_apply_verdicts_replaces_detector_helmet():
    cap_as_helmet = Detection("helmet", 0.85, (130, 50, 170, 90))
    vest = Detection("vest", 0.9, (110, 150, 190, 300))
    out = apply_verdicts([PERSON, cap_as_helmet, vest], [(PERSON, cap_as_helmet.box, "no_helmet", 0.9)])
    names = sorted(d.name for d in out)
    assert names == ["no_helmet", "person", "vest"]
    nh = next(d for d in out if d.name == "no_helmet")
    assert nh.conf == pytest.approx(0.9) and nh.track_id == 3
    assert sorted(d.name for d in apply_verdicts([PERSON], [(PERSON, (130, 50, 170, 90), "helmet", 0.8)])) == ["helmet", "person"]


def test_detector_verdict_and_fusion_modes():
    helmet = Detection("helmet", 0.8, (130, 50, 170, 90))
    assert detector_verdict(PERSON, [helmet]) == (True, 0.8)
    assert detector_verdict(PERSON, [helmet, Detection("no_helmet", 0.9, (130, 50, 170, 90))]) == (False, 0.9)
    assert detector_verdict(PERSON, []) == (False, 0.0)
    # Mũ lưỡi trai: detector nói có mũ (0.8), bộ phân loại nói không (p = 0.2)
    assert fuse(0.2, True, 0.8, mode="and") == ("no_helmet", pytest.approx(0.8))
    assert fuse(0.2, True, 0.8, mode="or") == ("helmet", pytest.approx(0.8))
    assert fuse(0.2, True, 0.8, mode="override") == ("no_helmet", pytest.approx(0.8))
    # Hai bên đồng ý có mũ → lấy độ tin cậy cao hơn
    assert fuse(0.9, True, 0.6, mode="and") == ("helmet", pytest.approx(0.9))
    # Detector không thấy gì ở đầu, bộ phân loại nói có mũ: `and` → không chắc chắn (0.5)
    assert fuse(0.9, False, 0.0, mode="and") == ("no_helmet", 0.5)
    with pytest.raises(ValueError):
        fuse(0.5, True, 0.5, mode="xor")


def test_head_check_end_to_end_with_fake_classifier():
    frame = np.zeros((480, 640, 3), np.uint8)
    hc = HeadCheck(HeadClassifier(model=FakeClsModel([0.2])), threshold=0.5, mode="override")
    cut = Detection("person", 0.9, (300, 0, 400, 400), track_id=9)  # bị cắt mất đầu → không kiểm tra
    out = hc(frame, [PERSON, Detection("helmet", 0.9, (130, 50, 170, 90)), cut])
    assert sorted(d.name for d in out) == ["no_helmet", "person", "person"]
    assert hc.classifier.model.calls == 1


def test_classifier_requires_helmet_class():
    class Bad(FakeClsModel):
        names = {0: "cat", 1: "dog"}

    with pytest.raises(ValueError, match="helmet"):
        HeadClassifier(model=Bad([0.5]))
    with pytest.raises(FileNotFoundError):
        HeadClassifier("missing.pt")


def test_bootstrap_ci_contains_value_and_narrows():
    per = np.array([[1, 0]] * 80 + [[0, 1]] * 20)
    v, lo, hi = bootstrap_ci(per, lambda s: ratio(s[0], s[0] + s[1]), n_boot=500)
    assert v == pytest.approx(0.8) and lo < 0.8 < hi and hi - lo < 0.2
    big = np.tile(per, (10, 1))
    _, lo2, hi2 = bootstrap_ci(big, lambda s: ratio(s[0], s[0] + s[1]), n_boot=500)
    assert hi2 - lo2 < hi - lo


def test_detector_decision_and_counts():
    head = (100, 100, 140, 140)
    assert detector_says_helmet(head, [("helmet", 0.8, (95, 90, 145, 140))])
    assert not detector_says_helmet(head, [("helmet", 0.4, (95, 90, 145, 140)), ("no_helmet", 0.7, (100, 100, 140, 140))])
    assert not detector_says_helmet(head, [("helmet", 0.9, (300, 300, 340, 340))])
    c = counts_for(["no_helmet", "no_helmet", "helmet", "helmet"], [False, True, True, False])
    assert list(c) == [1, 1, 1, 1]


def test_summary_sweep_and_markdown():
    per = np.array([[2, 0, 1, 1], [1, 1, 2, 0]])
    s = summarize(per)
    assert s["TP"] == 3 and s["sensitivity"][0] == pytest.approx(0.75) and s["specificity"][0] == pytest.approx(0.75)
    sweep = threshold_sweep([["no_helmet", "helmet"]], [[0.2, 0.9]], [0.5])
    assert sweep == [{"threshold": 0.5, "sensitivity": 1.0, "specificity": 1.0}]
    md = to_markdown({"Detector": s}, sweep, {"data": "d", "split": "test", "heads": 8, "images": 2, "min_side": 12})
    assert "| Detector | 0.750 [" in md and "| 0.50 | 1.000 | 1.000 |" in md


def test_make_head_crops_end_to_end(tmp_path):
    def make(root, split, n, lines):
        (root / "images" / split).mkdir(parents=True)
        (root / "labels" / split).mkdir(parents=True)
        for i in range(n):
            Image.fromarray(np.full((200, 300, 3), 100, np.uint8)).save(root / "images" / split / f"{split}{i}.jpg")
            (root / "labels" / split / f"{split}{i}.txt").write_text(lines)

    cppe, sh17, out = tmp_path / "cppe", tmp_path / "sh17", tmp_path / "out"
    make(cppe, "train", 2, "0 0.5 0.2 0.1 0.15\n6 0.2 0.2 0.1 0.15\n2 0.5 0.5 0.3 0.3\n")
    make(cppe, "val", 1, "0 0.5 0.2 0.1 0.15\n")
    make(sh17, "train", 3, "6 0.5 0.2 0.1 0.15\n6 0.7 0.2 0.1 0.15\n6 0.9 0.2 0.01 0.01\n")
    make(sh17, "test", 1, "6 0.5 0.2 0.1 0.15\n0 0.2 0.2 0.1 0.15\n")
    mhc.main(["--cppe", str(cppe), "--sh17", str(sh17), "--out", str(out), "--val-frac", "0", "--max-neg-ratio", "2"])
    n = lambda split, cls: len(list((out / split / cls).glob("*.jpg"))) if (out / split / cls).exists() else 0
    assert n("train", "helmet") == 2 and n("train", "no_helmet") <= 4  # cân bằng 2:1
    assert n("test", "helmet") == 1 and n("test", "no_helmet") == 1
    assert (out / "report.json").exists()


def test_split_fit_keeps_photographers_together(tmp_path):
    import json
    from pathlib import Path

    from src.safesight.data.split_fit import split_fit

    raw, conv = tmp_path / "raw", tmp_path / "conv"
    (raw / "meta-data").mkdir(parents=True)
    (conv / "images" / "train").mkdir(parents=True)
    for i in range(100):  # nhóm 2 ảnh ≤ 3% tổng → được vào val
        Image.fromarray(np.zeros((8, 8, 3), np.uint8)).save(conv / "images" / "train" / f"im{i}.jpg")
        (raw / "meta-data" / f"im{i}.json").write_text(json.dumps({"photographer_id": i // 2}))
    rep = split_fit(raw, conv, val_frac=0.2)
    fit = (conv / "train_fit.txt").read_text().split()
    val = (conv / "train_val.txt").read_text().split()
    assert rep["fit"] + rep["val"] == 100 and len(fit) == rep["fit"] and val[0].startswith("./images/train/")
    owner = lambda line: int(Path(line).stem[2:]) // 2
    assert not {owner(l) for l in fit} & {owner(l) for l in val}
