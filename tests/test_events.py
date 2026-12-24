import time

import cv2
import numpy as np
import pytest

from src.safesight.events import EventStore, evidence_crop, violation_confidence
from src.safesight.rules import Detection, Violation

PERSON = Detection("person", 0.88, (100, 40, 200, 440), track_id=7)
NO_HELMET = Detection("no_helmet", 0.62, (130, 40, 170, 90))


def test_violation_confidence():
    from src.safesight.calibration import display_conf

    miss = Violation(7, "missing:helmet", "khu-may-dap")
    assert violation_confidence(miss, [PERSON, NO_HELMET]) == pytest.approx(display_conf(0.62))
    assert violation_confidence(miss, [PERSON]) == pytest.approx(display_conf(0.88))  # không thấy mũ → theo hộp người
    assert violation_confidence(Violation(7, "intrusion", "z"), [PERSON, NO_HELMET]) == pytest.approx(display_conf(0.88))
    assert violation_confidence(miss, []) == 0.0
    head = Detection("no_helmet", 0.62, NO_HELMET.box, source="head_check")  # head-check dùng nhiệt độ riêng
    assert violation_confidence(miss, [PERSON, head]) == pytest.approx(display_conf(0.62, "head_check"))


def test_display_conf_direction():
    from src.safesight.calibration import display_conf

    # configs/calibration.json (v1.0): detector isotonic, head-check temperature – fit trên val
    assert display_conf(0.6) > 0.6 and display_conf(0.9) > 0.9   # detector thiếu tự tin ở vùng vừa – cao
    assert 0.3 < display_conf(0.35) < 0.6                        # #51: vùng thấp không còn bị kéo về ~0,18
    assert display_conf(0.9, "head_check") < 0.9                 # head-check hơi quá tự tin
    grid = [display_conf(c / 100) for c in range(25, 100)]
    assert all(a <= b for a, b in zip(grid, grid[1:]))           # đơn điệu: điểm thô cao hơn không hiển thị thấp hơn


def test_fit_isotonic_monotone_and_min_block():
    import numpy as np

    from src.safesight.calibration import fit_isotonic

    rng = np.random.default_rng(0)
    p = rng.uniform(0.25, 1, 2000)
    y = (rng.uniform(size=2000) < np.clip(p + 0.1, 0, 1)).astype(float)
    y[np.argsort(p)[:2]] = 0                                     # 2 mẫu sai ở đầu thấp không được tạo khối riêng
    xs, ys = fit_isotonic(p, y, min_count=50)
    assert np.all(np.diff(xs) > 0) and np.all(np.diff(ys) >= 0)
    assert ys[0] > 0.2 and abs(np.interp(0.6, xs, ys) - 0.7) < 0.08


def test_evidence_crop_blurs_heads():
    rng = np.random.default_rng(0)
    frame = rng.integers(0, 255, (480, 640, 3), dtype=np.uint8)
    crop = evidence_crop(frame, PERSON.box, [PERSON], pad=0)
    assert crop.shape[:2] == (400, 100)
    face = crop[40:115]  # vùng đầu = 120 px trên cùng, chừa 30 px trên cùng (vỏ mũ) – có nới 10% khi pixelate
    assert len(np.unique(face.reshape(-1, 3), axis=0)) <= 8 * 8 + 16  # mặt đã pixelate
    assert np.array_equal(crop[:20], frame[40:60, 100:200])           # đỉnh đầu / vỏ mũ còn thấy được
    assert np.array_equal(crop[300:], frame[340:440, 100:200])        # thân không đổi


def test_store_add_review_list_purge(tmp_path):
    store = EventStore(tmp_path / "events.db", retention_days=30)
    frame = np.full((480, 640, 3), 120, np.uint8)
    now = time.time()
    a = store.add(Violation(7, "missing:helmet", "khu-may-dap"), "cam-01", [PERSON, NO_HELMET], frame, t=now)
    b = store.add(Violation(7, "intrusion", "khu-may-dap"), "cam-01", [Detection("person", 0.3, PERSON.box, 7)],
                  t=now - 40 * 86400)
    ev = store.get(a)
    assert ev["severity"] == "thông thường" and ev["status"] == "mới" and ev["needs_review"] == 0
    assert cv2.imread(ev["snapshot"]) is not None
    old = store.get(b)
    assert old["severity"] == "nghiêm trọng" and old["needs_review"] == 1 and old["snapshot"] is None

    store.review(a, "bác bỏ", "Lan", "mũ thật, nhận nhầm")
    assert store.get(a)["status"] == "bác bỏ" and store.get(a)["reviewer"] == "Lan"
    assert [e["id"] for e in store.list(status="bác bỏ")] == [a]
    with pytest.raises(ValueError):
        store.review(a, "mới", "Lan")
    with pytest.raises(ValueError):
        store.review(a, "xác nhận", "  ")
    with pytest.raises(KeyError):
        store.review(999, "xác nhận", "Lan")

    assert store.purge() == 1 and store.get(b) is None and store.get(a) is not None
    store.retention_days = 0
    snap = store.get(a)["snapshot"]
    assert store.purge(now=now + 1) == 1 and not __import__("os").path.exists(snap)
