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

    assert display_conf(0.6) > 0.6                      # detector thiếu tự tin (T = 0,40) → hiển thị cao hơn
    assert display_conf(0.9, "head_check") < 0.9        # head-check hơi quá tự tin (T = 1,21)
    assert display_conf(0.5) == pytest.approx(0.5) and display_conf(0.0) < 0.01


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
