"""Luật an toàn của SafeSight Edge.

Nhận đầu ra của mô hình phát hiện (người, đồ bảo hộ) cho từng khung hình và trả về vi phạm:
  1. Gán đồ bảo hộ cho từng người theo vùng cơ thể (mũ ở đầu, áo phản quang ở thân).
  2. Kiểm tra người có đứng trong vùng nguy hiểm khi máy đang chạy hay không.
  3. Lọc báo động theo thời gian: chỉ báo khi vi phạm lặp lại N trong M khung gần nhất,
     tránh báo động giả do một khung hình nhiễu.

Mô-đun này không phụ thuộc mô hình hay camera nên kiểm thử được độc lập.
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field

Box = tuple[float, float, float, float]  # x1, y1, x2, y2 (pixel)
Point = tuple[float, float]

# Vùng cơ thể (tỷ lệ theo chiều cao hộp người, tính từ đỉnh đầu) mà mỗi loại PPE phải nằm trong.
PPE_BODY_REGION: dict[str, tuple[float, float]] = {
    "helmet": (0.0, 0.35),
    "goggles": (0.0, 0.35),
    "vest": (0.15, 0.85),
    "gloves": (0.3, 1.0),
    "boots": (0.75, 1.0),
}
PERSON_CLASSES = {"person"}


@dataclass(frozen=True)
class Detection:
    cls: str
    conf: float
    box: Box
    track_id: int | None = None

    @property
    def name(self) -> str:
        return self.cls.lower()


@dataclass(frozen=True)
class Zone:
    """Vùng giám sát vẽ trên khung hình camera."""

    name: str
    polygon: tuple[Point, ...]
    required_ppe: frozenset[str] = frozenset()
    no_entry_when_running: bool = False


@dataclass(frozen=True)
class Violation:
    track_id: int | None
    kind: str  # "missing:helmet", "intrusion"
    zone: str


def foot_point(box: Box) -> Point:
    """Điểm giữa cạnh dưới hộp: vị trí chân người trên mặt sàn."""
    x1, _, x2, y2 = box
    return ((x1 + x2) / 2, y2)


def point_in_polygon(pt: Point, polygon: tuple[Point, ...]) -> bool:
    """Thuật toán tia (ray casting)."""
    x, y = pt
    inside = False
    n = len(polygon)
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[(i + 1) % n]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
    return inside


def _area(box: Box) -> float:
    return max(0.0, box[2] - box[0]) * max(0.0, box[3] - box[1])


def overlap_ratio(inner: Box, outer: Box) -> float:
    """Tỷ lệ diện tích của `inner` nằm trong `outer`."""
    ix1, iy1 = max(inner[0], outer[0]), max(inner[1], outer[1])
    ix2, iy2 = min(inner[2], outer[2]), min(inner[3], outer[3])
    a = _area(inner)
    return _area((ix1, iy1, ix2, iy2)) / a if a > 0 else 0.0


def body_region(person: Box, top: float, bottom: float) -> Box:
    x1, y1, x2, y2 = person
    h = y2 - y1
    return (x1, y1 + top * h, x2, y1 + bottom * h)


def assign_ppe(person: Detection, items: list[Detection], min_overlap: float = 0.5) -> set[str]:
    """Các loại PPE mà người này đang mang (đúng vị trí trên cơ thể)."""
    worn = set()
    for item in items:
        region = PPE_BODY_REGION.get(item.name)
        if region and overlap_ratio(item.box, body_region(person.box, *region)) >= min_overlap:
            worn.add(item.name)
    return worn


def explicit_missing(person: Detection, items: list[Detection], min_overlap: float = 0.5) -> set[str]:
    """PPE bị mô hình báo thiếu trực tiếp (lớp `no_helmet`, `no_vest`...)."""
    missing = set()
    for item in items:
        if item.name.startswith("no_") and overlap_ratio(item.box, person.box) >= min_overlap:
            missing.add(item.name.removeprefix("no_"))
    return missing


def check_frame(
    detections: list[Detection],
    zones: list[Zone],
    machine_running: dict[str, bool] | None = None,
    min_conf: float = 0.4,
) -> list[Violation]:
    """Trả về vi phạm trong một khung hình."""
    machine_running = machine_running or {}
    dets = [d for d in detections if d.conf >= min_conf]
    persons = [d for d in dets if d.name in PERSON_CLASSES]
    items = [d for d in dets if d.name not in PERSON_CLASSES]

    violations = []
    for person in persons:
        foot = foot_point(person.box)
        worn = assign_ppe(person, items)
        flagged_missing = explicit_missing(person, items)
        for zone in zones:
            if not point_in_polygon(foot, zone.polygon):
                continue
            if zone.no_entry_when_running and machine_running.get(zone.name, False):
                violations.append(Violation(person.track_id, "intrusion", zone.name))
            for ppe in sorted(zone.required_ppe):
                if ppe not in worn or ppe in flagged_missing:
                    violations.append(Violation(person.track_id, f"missing:{ppe}", zone.name))
    return violations


@dataclass
class AlarmDebouncer:
    """Chỉ phát báo động khi cùng một vi phạm xuất hiện ở ít nhất `n` trong `m` khung gần nhất.

    Sau khi đã báo, cùng vi phạm đó bị im lặng trong `cooldown` khung để không báo lặp.
    """

    n: int = 5
    m: int = 8
    cooldown: int = 90
    _history: dict = field(default_factory=lambda: defaultdict(deque))
    _silenced_until: dict = field(default_factory=dict)
    _frame: int = 0

    def update(self, violations: list[Violation]) -> list[Violation]:
        self._frame += 1
        current = set(violations)
        keys = set(self._history) | current
        confirmed = []
        for v in keys:
            hist = self._history[v]
            hist.append(v in current)
            if len(hist) > self.m:
                hist.popleft()
            if sum(hist) >= self.n and self._frame >= self._silenced_until.get(v, 0):
                confirmed.append(v)
                self._silenced_until[v] = self._frame + self.cooldown
            if not any(hist):
                del self._history[v]
        return sorted(confirmed, key=lambda v: (str(v.track_id), v.kind, v.zone))
