"""Nhật ký vi phạm (SQLite) + ảnh bằng chứng đã làm mờ đầu/mặt.

Mỗi đợt vi phạm (một lần `AlarmDebouncer.update` trả về) là một sự kiện:
  thời điểm, camera, vùng, người (#track), loại, mức độ, độ tin cậy, ảnh bằng chứng,
  trạng thái (mới / xác nhận / bác bỏ) và người xem xét → human-in-the-loop trên dashboard.

Quyền riêng tư (docs/ROADMAP.md 2.6):
  - Ảnh bằng chứng chỉ là vùng quanh người vi phạm, đầu của MỌI người trong ảnh bị pixelate TRƯỚC khi ghi đĩa;
    ghi bằng OpenCV nên không có EXIF.
  - Chỉ lưu sự kiện vi phạm, không lưu video. Sự kiện và ảnh quá `retention_days` (mặc định 30) bị xóa.
"""

from __future__ import annotations

import sqlite3
import time
from contextlib import closing
from pathlib import Path

import cv2
import numpy as np

from .privacy import pixelate_regions, privacy_boxes
from .rules import PERSON_CLASSES, Box, Detection, Violation, overlap_ratio

STATUSES = ("mới", "xác nhận", "bác bỏ")
REVIEW_BELOW = 0.5   # độ tin cậy thấp hơn → gắn nhãn "cần người xem", không bật còi
SEVERITY = {"intrusion": "nghiêm trọng"}  # còn lại: "thông thường"

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    time        REAL    NOT NULL,
    camera      TEXT    NOT NULL,
    zone        TEXT    NOT NULL,
    track_id    INTEGER,
    kind        TEXT    NOT NULL,
    severity    TEXT    NOT NULL,
    confidence  REAL    NOT NULL,
    needs_review INTEGER NOT NULL DEFAULT 0,
    snapshot    TEXT,
    status      TEXT    NOT NULL DEFAULT 'mới',
    reviewer    TEXT,
    reviewed_at REAL,
    note        TEXT
);
CREATE INDEX IF NOT EXISTS idx_events_time ON events(time);
"""


def find_person(v: Violation, detections: list[Detection]) -> Detection | None:
    persons = [d for d in detections if d.name in PERSON_CLASSES]
    if v.track_id is not None:
        for p in persons:
            if p.track_id == v.track_id:
                return p
    return max(persons, key=lambda d: d.conf, default=None)


def violation_confidence(v: Violation, detections: list[Detection]) -> float:
    """Độ tin cậy (ĐÃ HIỆU CHỈNH, calibration.display_conf) của một vi phạm – hiển thị và ghi nhật ký.

    - Thiếu PPE và có hộp `no_<ppe>` trên người → độ tin cậy cao nhất của các hộp đó.
    - Thiếu PPE vì không thấy đồ bảo hộ, hoặc xâm nhập → độ tin cậy của hộp người.
    """
    from .calibration import display_conf

    person = find_person(v, detections)
    if person is None:
        return 0.0
    if v.kind.startswith("missing:"):
        flag = "no_" + v.kind.split(":", 1)[1]
        confs = [display_conf(d.conf, d.source) for d in detections
                 if d.name == flag and overlap_ratio(d.box, person.box) >= 0.5]
        if confs:
            return max(confs)
    return display_conf(person.conf, person.source)


def evidence_crop(frame: np.ndarray, person: Box, detections: list[Detection], pad: float = 0.25) -> np.ndarray:
    """Vùng quanh người vi phạm, đầu / mặt của mọi người đã bị pixelate (`privacy.privacy_boxes`)."""
    blurred = pixelate_regions(frame, privacy_boxes(detections, frame.shape[0]))
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = person
    px, py = (x2 - x1) * pad, (y2 - y1) * pad
    x1, y1 = max(0, int(x1 - px)), max(0, int(y1 - py))
    x2, y2 = min(w, int(x2 + px)), min(h, int(y2 + py))
    return blurred[y1:y2, x1:x2] if x2 - x1 > 1 and y2 - y1 > 1 else blurred


class EventStore:
    def __init__(self, db_path: str | Path = "runs/events/events.db", snapshot_dir: str | Path | None = None,
                 retention_days: float = 30):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.snapshot_dir = Path(snapshot_dir) if snapshot_dir else self.db_path.parent / "snapshots"
        self.retention_days = retention_days
        with closing(self._connect()) as con:
            con.executescript(SCHEMA)
        self.purge()

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.db_path, timeout=5)
        con.row_factory = sqlite3.Row
        return con

    def add(self, v: Violation, camera: str, detections: list[Detection], frame: np.ndarray | None = None,
            t: float | None = None) -> int:
        t = time.time() if t is None else t
        conf = violation_confidence(v, detections)
        with closing(self._connect()) as con, con:
            cur = con.execute(
                "INSERT INTO events (time, camera, zone, track_id, kind, severity, confidence, needs_review)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (t, camera, v.zone, v.track_id, v.kind, SEVERITY.get(v.kind, "thông thường"), conf,
                 int(conf < REVIEW_BELOW)))
            event_id = int(cur.lastrowid)
            person = find_person(v, detections)
            if frame is not None and person is not None:
                path = self.snapshot_dir / time.strftime("%Y-%m-%d", time.localtime(t)) / f"{event_id}.jpg"
                path.parent.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(path), evidence_crop(frame, person.box, detections))
                con.execute("UPDATE events SET snapshot = ? WHERE id = ?", (str(path), event_id))
        return event_id

    def list(self, limit: int = 200, status: str | None = None) -> list[dict]:
        sql, args = "SELECT * FROM events", []
        if status:
            sql, args = sql + " WHERE status = ?", [status]
        with closing(self._connect()) as con:
            rows = con.execute(sql + " ORDER BY time DESC, id DESC LIMIT ?", [*args, limit]).fetchall()
        return [dict(r) for r in rows]

    def get(self, event_id: int) -> dict | None:
        with closing(self._connect()) as con:
            row = con.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
        return dict(row) if row else None

    def review(self, event_id: int, status: str, reviewer: str, note: str = "") -> None:
        if status not in STATUSES[1:]:
            raise ValueError(f"Trạng thái xem xét phải là {STATUSES[1:]}, nhận: {status}")
        if not reviewer.strip():
            raise ValueError("Cần tên người xem xét")
        with closing(self._connect()) as con, con:
            cur = con.execute("UPDATE events SET status = ?, reviewer = ?, reviewed_at = ?, note = ? WHERE id = ?",
                              (status, reviewer.strip(), time.time(), note.strip(), event_id))
        if cur.rowcount == 0:
            raise KeyError(f"Không có sự kiện #{event_id}")

    def purge(self, now: float | None = None) -> int:
        """Xóa sự kiện và ảnh bằng chứng cũ hơn `retention_days`. Trả về số sự kiện đã xóa."""
        cutoff = (time.time() if now is None else now) - self.retention_days * 86400
        with closing(self._connect()) as con, con:
            old = con.execute("SELECT id, snapshot FROM events WHERE time < ?", (cutoff,)).fetchall()
            for r in old:
                if r["snapshot"]:
                    Path(r["snapshot"]).unlink(missing_ok=True)
            con.execute("DELETE FROM events WHERE time < ?", (cutoff,))
        return len(old)
