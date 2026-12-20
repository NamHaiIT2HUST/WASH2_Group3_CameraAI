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

from .rules import Detection, Violation, Zone, group_by_person

# Màu BGR
GREEN, RED, YELLOW, WHITE, ORANGE = (40, 170, 40), (40, 40, 220), (0, 200, 255), (255, 255, 255), (0, 140, 255)
FONT_CANDIDATES = ["arial.ttf", "segoeui.ttf", "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]

DISCLAIMER = "Hỗ trợ an toàn – không thay thế cán bộ an toàn"
REVIEW_BELOW = 0.5  # cùng ngưỡng với events.REVIEW_BELOW
PPE_TEXT = {"helmet": "mũ bảo hộ", "vest": "áo phản quang", "gloves": "găng tay", "goggles": "kính bảo hộ", "boots": "ủng"}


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


def describe(track_id: int | None, zone: str, kinds: list[str], conf: float | None = None) -> str:
    """Một dòng mô tả mọi vi phạm của một người trong một vùng.

    Ví dụ: `Người #7 · khu-may-dap · thiếu mũ bảo hộ, áo phản quang · vào vùng cấm khi máy chạy · tin cậy 0.82`
    """
    parts = [f"Người #{track_id}" if track_id is not None else "Người", zone]
    missing = [PPE_TEXT.get(k.split(":", 1)[1], k.split(":", 1)[1]) for k in kinds if k.startswith("missing:")]
    if missing:
        parts.append("thiếu " + ", ".join(missing))
    if "intrusion" in kinds:
        parts.append("vào vùng cấm khi máy chạy")
    if conf is not None:
        parts.append(f"tin cậy {conf:.2f}" + (" (cần người xem)" if conf < REVIEW_BELOW else ""))
    return " · ".join(parts)


def alert_lines(violations: list[Violation], confidences: dict[Violation, float] | None = None) -> list[str]:
    """Một dòng mỗi (người, vùng); độ tin cậy của dòng = cao nhất trong các vi phạm của người đó."""
    lines = []
    for tid, zone, kinds in group_by_person(violations):
        confs = [confidences[Violation(tid, k, zone)] for k in kinds if confidences and Violation(tid, k, zone) in confidences]
        lines.append(describe(tid, zone, kinds, max(confs) if confs else None))
    return lines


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
    confidences: dict[Violation, float] | None = None,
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
    lines = alert_lines(alerts, confidences)
    if lines:
        cv2.rectangle(frame, (0, 0), (w, 4 + int(26 * scale) * (len(lines) + 1)), (0, 0, 120), -1)
        texts.append(("CẢNH BÁO AN TOÀN", (10, 4), int(20 * scale), WHITE))
        for i, line in enumerate(lines):
            texts.append((line, (10, 4 + int(26 * scale) * (i + 1)), int(18 * scale), WHITE))

    # Chân trang
    footer = f"Khu vực có camera AI giám sát · {DISCLAIMER} · [m] máy · [q] thoát"
    if fps is not None:
        footer = f"{fps:4.1f} FPS · " + footer
    texts.append((footer, (10, h - int(26 * scale)), int(16 * scale), ORANGE))
    return _put_texts(frame, texts)
