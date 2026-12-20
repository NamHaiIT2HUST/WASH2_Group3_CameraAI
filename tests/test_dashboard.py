import time

import numpy as np

from src.safesight.dashboard import event_rows, kind_text, shift_of, summary, summary_markdown
from src.safesight.events import EventStore
from src.safesight.rules import Detection, Violation


def test_texts_and_shift():
    assert kind_text("missing:helmet") == "thiếu mũ bảo hộ" and kind_text("intrusion").startswith("vào vùng cấm")
    t = time.mktime((2026, 12, 20, 23, 0, 0, 0, 0, -1))
    assert shift_of(t).startswith("Ca 3") and shift_of(t - 10 * 3600).startswith("Ca 1")


def test_rows_and_summary(tmp_path):
    store = EventStore(tmp_path / "e.db")
    p = Detection("person", 0.9, (10, 10, 50, 150), 3)
    a = store.add(Violation(3, "missing:helmet", "z1"), "cam-01", [p], np.zeros((200, 200, 3), np.uint8))
    b = store.add(Violation(3, "intrusion", "z1"), "cam-01", [Detection("person", 0.3, p.box, 3)])
    store.add(Violation(4, "missing:vest", "z2"), "cam-01", [Detection("person", 0.7, p.box, 4)])
    store.review(a, "xác nhận", "Lan")
    store.review(b, "bác bỏ", "Lan")
    events = store.list()
    rows = event_rows(events)
    assert len(rows) == 3 and rows[-1][0] == a and rows[-1][8] == "xác nhận"
    assert any("cần xem" in r[7] for r in rows)  # tin cậy 0.3
    s = summary(events)
    assert (s["total"], s["new"], s["confirmed"], s["rejected"], s["critical"]) == (3, 1, 1, 1, 1)
    assert s["rejection_rate"] == 0.5 and sum(n for _, n in s["by_shift"]) == 3
    assert "**50%**" in summary_markdown(s)
    assert "chưa có" in summary_markdown(summary([]))


def test_detail_markdown_shows_review():
    from src.safesight.dashboard import detail_markdown

    e = {"id": 5, "kind": "missing:helmet", "severity": "thông thường", "time": 0, "camera": "cam-01", "zone": "z",
         "track_id": 2, "confidence": 0.42, "needs_review": 1, "status": "bác bỏ", "reviewer": "Lan", "note": "mũ thật"}
    md = detail_markdown(e)
    assert "#5 · thiếu mũ bảo hộ" in md and "cần người xem" in md and "**bác bỏ** bởi Lan – mũ thật" in md
