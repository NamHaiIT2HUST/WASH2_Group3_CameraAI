"""Bảo vệ quyền riêng tư của công nhân.

- Làm mờ (pixelate) vùng đầu/mặt trước khi lưu hoặc hiển thị ảnh bằng chứng vi phạm.
- Xóa metadata (EXIF, GPS, thông tin thiết bị) khỏi ảnh trước khi đưa vào bộ dữ liệu.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from .rules import PERSON_CLASSES, Box, Detection, body_region

# Hộp của các lớp đeo trên đầu: luôn chứa đầu / mặt → luôn làm mờ (nới thêm HEAD_ITEM_PAD mỗi phía)
HEAD_ITEMS = {"helmet", "no_helmet", "goggles", "no_goggles", "no_goggle"}
HEAD_ITEM_PAD = 0.3
CUT_HEAD_WIDTH = 0.6  # người bị cắt ở mép dưới (ngồi gần camera): đầu cao ≈ 0,6 × bề rộng hộp


def head_box(person: Box, ratio: float = 0.3) -> Box:
    """Vùng đầu ước lượng từ hộp người: phần trên cùng của hộp."""
    return body_region(person, 0.0, ratio)


def privacy_boxes(detections: list[Detection], frame_height: int, edge: float = 2.0) -> list[Box]:
    """Mọi vùng cần làm mờ trong một khung hình.

    - Đầu ước lượng của mỗi người (30% trên của hộp). Nếu hộp người chạm mép dưới khung hình (người ngồi gần
      webcam, chỉ thấy nửa trên) thì tỷ lệ 30% chỉ trùm lên tóc → dùng chiều cao 0,6 × bề rộng hộp.
    - Hộp `helmet` / `no_helmet` / kính của detector (nới 30%): chính là vị trí đầu, kể cả khi hộp người lệch.
    """
    boxes = []
    for d in detections:
        x1, y1, x2, y2 = d.box
        if d.name in PERSON_CLASSES:
            h = (y2 - y1) * 0.3
            if y2 >= frame_height - edge:
                h = min(y2 - y1, max(h, CUT_HEAD_WIDTH * (x2 - x1)))
            boxes.append((x1, y1, x2, y1 + h))
        elif d.name in HEAD_ITEMS:
            px, py = (x2 - x1) * HEAD_ITEM_PAD, (y2 - y1) * HEAD_ITEM_PAD
            boxes.append((x1 - px, y1 - py, x2 + px, y2 + py))
    return boxes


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
        clean = Image.frombytes(img.mode, img.size, img.tobytes())
        if img.mode == "P":
            clean.putpalette(img.getpalette())
        clean.save(dst)
