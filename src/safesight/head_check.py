"""Head-check: kiểm tra lại vùng đầu bằng một bộ phân loại nhỏ (mũ bảo hộ / không).

Vì sao: kiểm tra 60 ca lỗi trên SH17 (docs/experiments/a3-prototype.md mục 5.1) cho thấy detector coi mũ lưỡi
trai, mũ vải, khăn hijab… là mũ bảo hộ → người không được bảo vệ mà không bị cảnh báo. Bộ phân loại chỉ nhìn
ảnh cắt vùng đầu và được học với các "mẫu âm khó" đó.

Luồng cho mỗi người trong khung hình:
  1. Lấy hộp đầu: ưu tiên hộp `helmet` / `no_helmet` của detector nằm trong vùng đầu người; nếu không có thì
     ước lượng từ phần trên của hộp người.
  2. Cắt ảnh vuông quanh đầu → bộ phân loại → xác suất có mũ bảo hộ.
  3. Bỏ phiếu theo `track_id` qua K khung gần nhất (trung bình xác suất) để ổn định.
  4. Thay kết quả `helmet` / `no_helmet` của detector cho người đó bằng kết luận của head-check.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .rules import PERSON_CLASSES, Box, Detection, body_region, overlap_ratio

HEAD_CLASSES = ("helmet", "no_helmet")
HEAD_REGION = (0.0, 0.35)   # vùng đầu trên hộp người (giống rules.PPE_BODY_REGION["helmet"])
HEAD_HEIGHT = 0.22          # chiều cao đầu ước lượng, tỷ lệ theo chiều cao hộp người


def estimate_head_box(person: Box) -> Box:
    """Hộp đầu ước lượng: hình vuông ở giữa phía trên hộp người."""
    x1, y1, x2, y2 = person
    side = min(x2 - x1, (y2 - y1) * HEAD_HEIGHT)
    cx = (x1 + x2) / 2
    return (cx - side / 2, y1, cx + side / 2, y1 + side)


def head_box_for(person: Detection, items: list[Detection]) -> tuple[Box, bool]:
    """(hộp đầu, có lấy từ detector không). Ưu tiên hộp helmet/no_helmet tin cậy nhất trong vùng đầu."""
    region = body_region(person.box, *HEAD_REGION)
    cands = [d for d in items if d.name in HEAD_CLASSES and overlap_ratio(d.box, region) >= 0.5]
    if cands:
        return max(cands, key=lambda d: d.conf).box, True
    return estimate_head_box(person.box), False


def square_crop(img: np.ndarray, box: Box, margin: float = 0.3, size: int = 128) -> np.ndarray:
    """Cắt hình vuông quanh `box` (nới rộng `margin` mỗi phía), phần tràn ra ngoài ảnh được lấp bằng mép ảnh."""
    x1, y1, x2, y2 = box
    side = max(x2 - x1, y2 - y1) * (1 + 2 * margin)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    sx1, sy1 = int(round(cx - side / 2)), int(round(cy - side / 2))
    s = max(1, int(round(side)))
    h, w = img.shape[:2]
    pad = max(0, -sx1, -sy1, sx1 + s - w, sy1 + s - h)
    if pad:
        img = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
        sx1, sy1 = sx1 + pad, sy1 + pad
    crop = img[sy1:sy1 + s, sx1:sx1 + s]
    return cv2.resize(crop, (size, size), interpolation=cv2.INTER_AREA)


class HeadClassifier:
    """Bọc mô hình phân loại Ultralytics (`yolo26n-cls` đã huấn luyện 2 lớp helmet / no_helmet)."""

    def __init__(self, weights: str | Path | None = None, imgsz: int = 128, device=None, model: Any = None):
        if model is None:
            if weights is None or not Path(weights).exists():
                raise FileNotFoundError(f"Không thấy trọng số head-check: {weights}")
            from ultralytics import YOLO

            model = YOLO(str(weights))
        names = model.names if isinstance(model.names, dict) else dict(enumerate(model.names))
        idx = [i for i, n in names.items() if str(n) == "helmet"]
        if not idx:
            raise ValueError(f"Mô hình head-check phải có lớp 'helmet', hiện có: {list(names.values())}")
        self.model, self.helmet_idx, self.imgsz, self.device = model, int(idx[0]), imgsz, device

    def prob_helmet(self, crops: list[np.ndarray]) -> list[float]:
        if not crops:
            return []
        kwargs = dict(imgsz=self.imgsz, verbose=False)
        if self.device is not None:
            kwargs["device"] = self.device
        results = self.model.predict(crops, **kwargs)
        out = []
        for r in results:
            data = r.probs.data
            data = data.cpu().numpy() if hasattr(data, "cpu") else np.asarray(data)
            out.append(float(data[self.helmet_idx]))
        return out


@dataclass
class HeadVoter:
    """Trung bình xác suất có mũ của mỗi `track_id` qua `window` khung gần nhất."""

    window: int = 8
    forget_after: int = 300
    _probs: dict = field(default_factory=dict)
    _last_seen: dict = field(default_factory=dict)
    _frame: int = 0

    def tick(self) -> None:
        self._frame += 1
        for tid in [t for t, f in self._last_seen.items() if self._frame - f > self.forget_after]:
            self._probs.pop(tid, None)
            self._last_seen.pop(tid, None)

    def vote(self, track_id: int | None, prob: float) -> float:
        if track_id is None:
            return prob
        q = self._probs.setdefault(track_id, deque(maxlen=self.window))
        q.append(prob)
        self._last_seen[track_id] = self._frame
        return float(np.mean(q))


def apply_verdicts(detections: list[Detection], verdicts: list[tuple[Detection, Box, float]],
                   threshold: float = 0.5) -> list[Detection]:
    """Thay helmet/no_helmet trong vùng đầu của mỗi người đã kiểm tra bằng một hộp theo kết luận head-check."""
    checked = [(p, body_region(p.box, *HEAD_REGION)) for p, _, _ in verdicts]
    kept = [d for d in detections
            if not (d.name in HEAD_CLASSES and any(overlap_ratio(d.box, r) >= 0.5 for _, r in checked))]
    for person, hbox, prob in verdicts:
        name, conf = ("helmet", prob) if prob >= threshold else ("no_helmet", 1 - prob)
        kept.append(Detection(name, conf, hbox, person.track_id))
    return kept


class HeadCheck:
    """Gói đầy đủ: lấy hộp đầu → phân loại theo lô → bỏ phiếu theo track → thay kết quả detector."""

    def __init__(self, classifier: HeadClassifier, threshold: float = 0.5, window: int = 8,
                 margin: float = 0.3, min_side: float = 12.0):
        self.classifier, self.threshold, self.margin, self.min_side = classifier, threshold, margin, min_side
        self.voter = HeadVoter(window=window)

    def __call__(self, frame: np.ndarray, detections: list[Detection]) -> list[Detection]:
        self.voter.tick()
        persons = [d for d in detections if d.name in PERSON_CLASSES and d.box[1] > 2.0]  # bỏ người bị cắt mất đầu
        items = [d for d in detections if d.name not in PERSON_CLASSES]
        jobs = []
        for p in persons:
            hbox, _ = head_box_for(p, items)
            if min(hbox[2] - hbox[0], hbox[3] - hbox[1]) >= self.min_side:
                jobs.append((p, hbox))
        probs = self.classifier.prob_helmet(
            [square_crop(frame, hbox, self.margin, self.classifier.imgsz) for _, hbox in jobs])
        verdicts = [(p, hbox, self.voter.vote(p.track_id, pr)) for (p, hbox), pr in zip(jobs, probs)]
        return apply_verdicts(detections, verdicts, self.threshold)
