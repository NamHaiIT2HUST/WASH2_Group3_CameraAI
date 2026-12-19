"""Bảo vệ quyền riêng tư của công nhân.

- Làm mờ (pixelate) vùng đầu/mặt trước khi lưu hoặc hiển thị ảnh bằng chứng vi phạm.
- Xóa metadata (EXIF, GPS, thông tin thiết bị) khỏi ảnh trước khi đưa vào bộ dữ liệu.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .rules import Box, body_region


def head_box(person: Box, ratio: float = 0.3) -> Box:
    """Vùng đầu ước lượng từ hộp người: phần trên cùng của hộp."""
    return body_region(person, 0.0, ratio)


def pixelate_regions(image: np.ndarray, boxes: list[Box], blocks: int = 8, pad: float = 0.1) -> np.ndarray:
    """Trả về bản sao ảnh với các vùng `boxes` bị pixelate (không khôi phục được chi tiết khuôn mặt)."""
    out = image.copy()
    h, w = out.shape[:2]
    for x1, y1, x2, y2 in boxes:
        px, py = (x2 - x1) * pad, (y2 - y1) * pad
        x1, y1 = max(0, int(x1 - px)), max(0, int(y1 - py))
        x2, y2 = min(w, int(round(x2 + px))), min(h, int(round(y2 + py)))
        if x2 - x1 < 2 or y2 - y1 < 2:
            continue
        roi = out[y1:y2, x1:x2]
        small = cv2.resize(roi, (blocks, blocks), interpolation=cv2.INTER_LINEAR)
        out[y1:y2, x1:x2] = cv2.resize(small, (x2 - x1, y2 - y1), interpolation=cv2.INTER_NEAREST)
    return out


def strip_metadata(src: str | Path, dst: str | Path) -> None:
    """Lưu lại ảnh chỉ với dữ liệu điểm ảnh, bỏ toàn bộ EXIF/GPS/ICC."""
    with Image.open(src) as img:
        clean = Image.new(img.mode, img.size)
        clean.putdata(list(img.getdata()))
        if img.mode == "P":
            clean.putpalette(img.getpalette())
        clean.save(dst)
