"""Bộ phát hiện: bọc mô hình YOLO, trả về `list[Detection]` theo bộ lớp dự án.

- Tên lớp gốc của mô hình (ví dụ `Person`, `no_goggle`) được đổi sang bộ lớp dự án theo `configs/classes.yaml`;
  lớp bị bỏ qua (ví dụ `boots`) không được trả về.
- `track=True` dùng ByteTrack tích hợp của Ultralytics để gắn `track_id` cho từng người qua các khung.
- `ultralytics` chỉ được import khi nạp trọng số thật, nên test / CI chạy được với mô hình giả.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from .config import ClassMap
from .rules import Detection


def _np(x) -> np.ndarray:
    if hasattr(x, "cpu"):
        x = x.cpu()
    if hasattr(x, "numpy"):
        x = x.numpy()
    return np.asarray(x)


class Detector:
    def __init__(
        self,
        weights: str | Path | None,
        class_map: ClassMap,
        conf: float = 0.35,
        imgsz: int = 640,
        device: str | int | None = None,
        tracker: str = "bytetrack.yaml",
        model: Any = None,
    ):
        if model is None:
            if weights is None:
                raise ValueError("Cần truyền `weights` hoặc `model`")
            if not Path(weights).exists():
                raise FileNotFoundError(f"Không thấy file trọng số: {weights}")
            from ultralytics import YOLO

            model = YOLO(str(weights))
        self.model = model
        self.last_speed: dict[str, float] = {}  # ms: preprocess / inference / postprocess của khung gần nhất
        self.conf, self.imgsz, self.device, self.tracker = conf, imgsz, device, tracker
        names = model.names
        names = names if isinstance(names, dict) else dict(enumerate(names))
        # id lớp của mô hình → tên lớp dự án (None = bỏ qua)
        self.id_to_project = {int(i): class_map.to_project(str(n)) for i, n in names.items()}
        unmapped = sorted(str(n) for i, n in names.items()
                          if self.id_to_project[int(i)] is None and str(n) not in class_map.ignored)
        if unmapped:
            raise ValueError(f"Lớp của mô hình chưa có trong classes.yaml (map/ignore): {unmapped}")

    def predict(self, frame: np.ndarray, track: bool = False) -> list[Detection]:
        kwargs = dict(conf=self.conf, imgsz=self.imgsz, verbose=False)
        if self.device is not None:
            kwargs["device"] = self.device
        if track:
            results = self.model.track(frame, persist=True, tracker=self.tracker, **kwargs)
        else:
            results = self.model.predict(frame, **kwargs)
        self.last_speed = dict(getattr(results[0], "speed", None) or {})
        boxes = results[0].boxes
        if boxes is None or len(_np(boxes.cls)) == 0:
            return []
        xyxy, confs, clss = _np(boxes.xyxy), _np(boxes.conf), _np(boxes.cls).astype(int)
        ids = _np(boxes.id).astype(int) if getattr(boxes, "id", None) is not None else [None] * len(clss)

        out = []
        for box, c, k, tid in zip(xyxy, confs, clss, ids):
            name = self.id_to_project.get(int(k))
            if name is None or float(c) < self.conf:
                continue
            out.append(Detection(name, float(c), tuple(float(v) for v in box), None if tid is None else int(tid)))
        return out
