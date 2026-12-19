"""Vẽ kết quả lên khung hình: vùng, hộp phát hiện, bảng cảnh báo, FPS, thông báo có camera AI.

Chữ tiếng Việt được vẽ bằng Pillow với font hệ thống (Arial / Segoe UI / DejaVu); nếu máy không có
font phù hợp thì tự bỏ dấu để vẫn đọc được.
"""

from __future__ import annotations

import unicodedata
from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .rules import Detection, Violation, Zone

# Màu BGR
GREEN, RED, YELLOW, WHITE, ORANGE = (40, 170, 40), (40, 40, 220), (0, 200, 255), (255, 255, 255), (0, 140, 255)
FONT_CANDIDATES = ["arial.ttf", "segoeui.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]

KIND_TEXT = {
    "intrusion": "Đi vào vùng cấm khi máy chạy",
    "missing:helmet": "Thiếu mũ bảo hộ",
    "missing:vest": "Thiếu áo phản quang",
    "missing:gloves": "Thiếu găng tay",
    "missing:goggles": "Thiếu kính bảo hộ",
}


def strip_accents(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


@lru_cache(maxsize=8)
def _font(size: int):
    for name in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return None


def violation_text(v: Violation) -> str:
    who = f"#{v.track_id}" if v.track_id is not None else "?"
    return f"{who} · {KIND_TEXT.get(v.kind, v.kind)} · {v.zone}"


def _put_texts(img: np.ndarray, items: list[tuple[str, tuple[int, int], int, tuple[int, int, int]]]) -> np.ndarray:
    """Vẽ nhiều dòng chữ trong một lần chuyển sang Pillow. items: (chữ, (x, y), cỡ, màu BGR)."""
    if not items:
        return img
    if _font(16) is None:
        for text, (x, y), size, color in items:
            cv2.putText(img, strip_accents(text), (x, y + size), cv2.FONT_HERSHEY_SIMPLEX, size / 30, color, 1, cv2.LINE_AA)
        return img
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil)
    for text, (x, y), size, (b, g, r) in items:
        draw.text((x, y), text, font=_font(size), fill=(r, g, b), stroke_width=2, stroke_fill=(0, 0, 0))
    return cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)


def draw_overlay(
    frame: np.ndarray,
    detections: list[Detection],
    zones: list[Zone],
    machine_running: dict[str, bool],
    alerts: list[Violation],
    fps: float | None = None,
) -> np.ndarray:
    """Trả về khung hình đã vẽ (có thể là mảng mới; `frame` cũng bị vẽ đè)."""
    h, w = frame.shape[:2]
    scale = max(0.6, w / 1280)
    texts = []

    # Vùng: vàng khi máy dừng, đỏ khi máy chạy
    overlay = frame.copy()
    for z in zones:
        pts = np.array(z.polygon, np.int32)
        color = RED if machine_running.get(z.name) else YELLOW
        cv2.fillPoly(overlay, [pts], color)
        cv2.polylines(frame, [pts], True, color, 2)
        state = "MÁY ĐANG CHẠY" if machine_running.get(z.name) else "máy dừng"
        x, y = pts[:, 0].min() + 8, pts[:, 1].min() + 6
        texts.append((f"{z.name} – {state}", (int(x), int(y)), int(18 * scale), color))
    cv2.addWeighted(overlay, 0.15, frame, 0.85, 0, dst=frame)

    # Hộp phát hiện
    for d in detections:
        x1, y1, x2, y2 = (int(v) for v in d.box)
        if d.name == "person":
            color, label = WHITE, f"người #{d.track_id}" if d.track_id is not None else "người"
        elif d.name.startswith("no_"):
            color, label = RED, d.name
        else:
            color, label = GREEN, d.name
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, max(1, int(2 * scale)))
        # Nhãn người đặt dưới chân hộp để không đè lên nhãn mũ ở đỉnh đầu
        ty = min(h - int(20 * scale), y2 + 2) if d.name == "person" else max(0, y1 - int(20 * scale))
        texts.append((f"{label} {d.conf:.2f}", (x1, ty), int(15 * scale), color))

    # Bảng cảnh báo
    if alerts:
        cv2.rectangle(frame, (0, 0), (w, 4 + int(26 * scale) * (len(alerts) + 1)), (0, 0, 120), -1)
        texts.append(("CẢNH BÁO AN TOÀN", (10, 4), int(20 * scale), WHITE))
        for i, v in enumerate(alerts):
            texts.append((violation_text(v), (10, 4 + int(26 * scale) * (i + 1)), int(18 * scale), WHITE))

    # Chân trang
    footer = "Khu vực có camera AI giám sát an toàn · [m] bật/tắt máy · [q] thoát"
    if fps is not None:
        footer = f"{fps:4.1f} FPS · " + footer
    texts.append((footer, (10, h - int(26 * scale)), int(16 * scale), ORANGE))
    return _put_texts(frame, texts)
