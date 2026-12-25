"""Nguồn khung hình có tự kết nối lại (A6, docs/ROADMAP.md mục 4.3).

- Webcam / camera IP (RTSP, HTTP): mất tín hiệu → trạng thái `lost`, thử mở lại sau 1, 2, 4 … giây (tối đa
  `max_backoff`), không chặn vòng lặp giao diện; mở lại được → `ok`. Chương trình không sập khi rút camera.
- File video: hết khung → `ended`.
- Khung hỏng (None, sai số kênh, kích thước 0) → `skip` (bỏ qua) và đếm trong `bad_frames`; quá `max_bad_in_row`
  khung hỏng liên tiếp → camera: `lost`, file: `ended`.

    src = FrameSource("rtsp://cam/1")
    status, frame = src.read()   # "ok" | "skip" | "lost" | "ended"
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

import cv2
import numpy as np


def is_live(source: str) -> bool:
    return source.isdigit() or source.lower().startswith(("rtsp://", "rtmp://", "http://", "https://"))


def valid_frame(frame) -> bool:
    return isinstance(frame, np.ndarray) and frame.ndim == 3 and frame.shape[2] == 3 and frame.size > 0


def lost_signal_frame(w: int, h: int, seconds: float, next_try: float) -> np.ndarray:
    """Khung thay thế khi mất tín hiệu: nền tối + thông báo (vẽ bằng bộ vẽ chữ tiếng Việt của draw.py)."""
    from .draw import _put_texts

    img = np.full((h, w, 3), 25, np.uint8)
    s = max(0.6, w / 1280)
    return _put_texts(img, [("MẤT TÍN HIỆU CAMERA", (int(30 * s), int(h / 2 - 60 * s)), int(36 * s), (60, 60, 230)),
                            (f"Đã mất {seconds:.0f} giây – thử kết nối lại sau {max(0.0, next_try):.0f} giây",
                             (int(30 * s), int(h / 2)), int(22 * s), (255, 255, 255)),
                            ("Không giám sát được khu vực này – cán bộ an toàn kiểm tra trực tiếp",
                             (int(30 * s), int(h / 2 + 40 * s)), int(20 * s), (0, 200, 255))])


@dataclass
class FrameSource:
    source: str
    opener: Callable[[str], object] | None = None   # để test: hàm trả về đối tượng giống cv2.VideoCapture
    clock: Callable[[], float] = time.monotonic
    max_backoff: float = 30.0
    max_bad_in_row: int = 30                          # khung hỏng liên tiếp quá số này → coi như mất tín hiệu
    loop: bool = False                                # file video: hết thì phát lại (test chạy liên tục)
    timeout_ms: int | None = 5000                     # camera IP: giới hạn thời gian mở / đọc một khung
    loops: int = 0
    live: bool = field(init=False)
    bad_frames: int = 0
    reconnects: int = 0
    lost_since: float | None = None
    _cap: object = None
    _next_try: float = 0.0
    _backoff: float = 1.0
    _bad_row: int = 0
    _size: tuple[int, int] = (1280, 720)

    def __post_init__(self):
        self.live = is_live(self.source)
        self._cap = self._open()
        if not self._is_open(self._cap):
            if not self.live:
                raise RuntimeError(f"Không mở được nguồn video: {self.source}")
            self._mark_lost()

    def _open(self):
        if self.opener is not None:
            return self.opener(self.source)
        if self.source.isdigit():
            return cv2.VideoCapture(int(self.source))
        if self.live and self.timeout_ms:
            # Luồng mạng: mặc định FFmpeg có thể treo hàng chục giây khi rớt mạng → đặt giới hạn mở / đọc (#54)
            return cv2.VideoCapture(self.source, cv2.CAP_FFMPEG, [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, self.timeout_ms,
                                                                  cv2.CAP_PROP_READ_TIMEOUT_MSEC, self.timeout_ms])
        return cv2.VideoCapture(self.source)

    @staticmethod
    def _is_open(cap) -> bool:
        return cap is not None and cap.isOpened()

    def _mark_lost(self) -> None:
        now = self.clock()
        if self.lost_since is None:
            self.lost_since, self._backoff = now, 1.0
        self._next_try = now + self._backoff
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    @property
    def fps(self) -> float:
        fps = self._cap.get(cv2.CAP_PROP_FPS) if self._is_open(self._cap) else 0
        return fps if fps and 1 <= fps <= 120 else 25.0

    def placeholder(self) -> np.ndarray:
        now = self.clock()
        return lost_signal_frame(*self._size, now - (self.lost_since or now), self._next_try - now)

    def read(self) -> tuple[str, np.ndarray | None]:
        if self.lost_since is not None:
            if self.clock() < self._next_try:
                return "lost", None
            self._cap = self._open()
            if not self._is_open(self._cap):
                self._backoff = min(self.max_backoff, self._backoff * 2)
                self._mark_lost()
                return "lost", None
            self.reconnects += 1
            self.lost_since, self._bad_row = None, 0
        ok, frame = self._cap.read()
        if not ok:
            if not self.live and self.loop and self.loops < 100_000:
                self._cap.release()
                self._cap = self._open()
                self.loops += 1
                ok, frame = self._cap.read() if self._is_open(self._cap) else (False, None)
        if not ok:
            if not self.live:
                return "ended", None
            self._mark_lost()
            return "lost", None
        if not valid_frame(frame):
            self.bad_frames += 1
            self._bad_row += 1
            if self._bad_row < self.max_bad_in_row:
                return "skip", None
            if not self.live:
                return "ended", None
            self._mark_lost()
            return "lost", None
        self._bad_row = 0
        self._size = (frame.shape[1], frame.shape[0])
        return "ok", frame

    def release(self) -> None:
        if self._cap is not None:
            self._cap.release()
