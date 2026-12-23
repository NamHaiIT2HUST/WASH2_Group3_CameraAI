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

from .calibration import display_conf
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


_MEASURE = ImageDraw.Draw(Image.new("RGB", (1, 1)))


@lru_cache(maxsize=512)
def _sprite(text: str, size: int, color: tuple[int, int, int]) -> tuple[np.ndarray, np.ndarray, int, int]:
    """Ảnh của một dòng chữ có viền đen: (màu BGR uint8, alpha uint8, dx, dy so với điểm neo).

    Nhãn lặp lại gần như y nguyên giữa các khung (tên vùng, chân trang, dòng cảnh báo, "no_helmet 0.83"), nên
    vẽ font một lần rồi dùng lại. Vẽ font mới mỗi khung tốn ~13 ms trên khung 1080p (A5, docs/benchmark.md).
    Lưu uint8 và tối đa 512 mục: bản float32 / 2048 mục làm RAM tăng ~5 MB / phút khi chạy liên tục
    (số track tăng mãi → nhãn mới liên tục), đầy cache ở hàng trăm MB (A6, test chạy 30 phút).
    """
    font = _font(size)
    x1, y1, x2, y2 = _MEASURE.textbbox((0, 0), text, font=font, stroke_width=2)
    im = Image.new("RGBA", (max(1, x2 - x1 + 2), max(1, y2 - y1 + 2)), (0, 0, 0, 0))
    b, g, r = color
    ImageDraw.Draw(im).text((1 - x1, 1 - y1), text, font=font, fill=(r, g, b, 255), stroke_width=2,
                            stroke_fill=(0, 0, 0, 255))
    rgba = np.asarray(im)
    return np.ascontiguousarray(rgba[..., 2::-1]), np.ascontiguousarray(rgba[..., 3:]), x1 - 1, y1 - 1


def _put_texts(img: np.ndarray, items: list[tuple[str, tuple[int, int], int, tuple[int, int, int]]]) -> np.ndarray:
    """Vẽ chữ (tiếng Việt) bằng Pillow. items: (chữ, (x, y), cỡ, màu BGR). Dán ảnh chữ đã cache (`_sprite`)."""
    if not items:
        return img
    if _font(16) is None:
        for text, (x, y), size, color in items:
            cv2.putText(img, strip_accents(text), (x, y + size), cv2.FONT_HERSHEY_SIMPLEX, size / 30, color, 1, cv2.LINE_AA)
        return img
    h, w = img.shape[:2]
    for text, (x, y), size, color in items:
        bgr, alpha, dx, dy = _sprite(text, size, tuple(int(c) for c in color))
        x0, y0 = x + dx, y + dy
        x1, y1 = max(0, x0), max(0, y0)
        x2, y2 = min(w, x0 + bgr.shape[1]), min(h, y0 + bgr.shape[0])
        if x2 <= x1 or y2 <= y1:
            continue
        sb = bgr[y1 - y0:y2 - y0, x1 - x0:x2 - x0].astype(np.float32)
        sa = alpha[y1 - y0:y2 - y0, x1 - x0:x2 - x0].astype(np.float32) / 255.0
        roi = img[y1:y2, x1:x2]
        roi[:] = (roi * (1 - sa) + sb * sa).astype(np.uint8)
    return img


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

    # Vùng: vàng khi máy dừng, đỏ khi máy chạy; tô mờ chỉ trong hình chữ nhật bao quanh vùng
    for z in zones:
        pts = np.array(z.polygon, np.int32)
        color = RED if machine_running.get(z.name) else YELLOW
        x1, y1 = max(0, pts[:, 0].min()), max(0, pts[:, 1].min())
        x2, y2 = min(w, pts[:, 0].max() + 1), min(h, pts[:, 1].max() + 1)
        if x2 > x1 and y2 > y1:
            roi = frame[y1:y2, x1:x2]
            tinted = roi.copy()
            cv2.fillPoly(tinted, [pts - (x1, y1)], color)
            cv2.addWeighted(tinted, 0.15, roi, 0.85, 0, dst=roi)
        cv2.polylines(frame, [pts], True, color, 2)
        state = "MÁY ĐANG CHẠY" if machine_running.get(z.name) else "máy dừng"
        texts.append((f"{z.name} – {state}", (int(x1 + 8), int(y1 + 6)), int(18 * scale), color))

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
        texts.append((f"{label} {display_conf(d.conf, d.source):.2f}", (x1, ty), int(15 * scale), color))

    # Bảng cảnh báo
    lines = alert_lines(alerts, confidences)
    if lines:
        cv2.rectangle(frame, (0, 0), (w, 4 + int(26 * scale) * (len(lines) + 1)), (0, 0, 120), -1)
        texts.append(("CẢNH BÁO AN TOÀN", (10, 4), int(20 * scale), WHITE))
        for i, line in enumerate(lines):
            texts.append((line, (10, 4 + int(26 * scale) * (i + 1)), int(18 * scale), WHITE))

    # Chân trang
    # FPS tách khỏi dòng chân trang để dòng chân trang (không đổi) được cache
    footer, size, fx = f"Khu vực có camera AI giám sát · {DISCLAIMER} · [m] máy · [q] thoát", int(16 * scale), 10
    if fps is not None and _font(size) is not None:
        texts.append((f"{fps:4.1f} FPS ·", (fx, h - int(26 * scale)), size, ORANGE))
        fx += int(_MEASURE.textlength("000.0 FPS · ", font=_font(size)))
    elif fps is not None:
        footer = f"{fps:4.1f} FPS · " + footer
    texts.append((footer, (fx, h - int(26 * scale)), size, ORANGE))
    return _put_texts(frame, texts)


def draw_notice(frame: np.ndarray, text: str) -> np.ndarray:
    """Dải cảnh báo hệ thống màu cam phía trên chân trang (ví dụ: chất lượng hình ảnh thấp)."""
    h, w = frame.shape[:2]
    scale = max(0.6, w / 1280)
    y = h - int(62 * scale)
    cv2.rectangle(frame, (0, y), (w, y + int(30 * scale)), (0, 90, 200), -1)
    return _put_texts(frame, [("CHÚ Ý: " + text, (10, y + int(5 * scale)), int(18 * scale), WHITE)])  # Arial không có ⚠
