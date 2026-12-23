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
# Chừa phần TRÊN CÙNG của vùng đầu (vỏ mũ) không làm mờ, chỉ che mặt: nếu che cả đầu thì cán bộ an toàn không xác minh
# được cảnh báo "thiếu mũ" từ ảnh bằng chứng (A6, chuẩn bị user test – mũ tối bị che kín ở ảnh báo nhầm)
KEEP_TOP = 0.25        # vùng đầu ước lượng từ hộp người: chừa 25% trên cùng
KEEP_HEAD_BOX = 0.40   # hộp đầu (no_helmet / kính): chừa 40% trên cùng CỦA HỘP (vỏ mũ tới ngang lông mày), mắt ở ~45–50%


def head_box(person: Box, ratio: float = 0.3) -> Box:
    """Vùng đầu ước lượng từ hộp người: phần trên cùng của hộp."""
    return body_region(person, 0.0, ratio)


def privacy_boxes(detections: list[Detection], frame_height: int, edge: float = 2.0,
                  keep_top: float = KEEP_TOP) -> list[Box]:
    """Mọi vùng cần làm mờ (khuôn mặt) trong một khung hình.

    - Đầu ước lượng của mỗi người (30% trên của hộp). Nếu hộp người chạm mép dưới khung hình (người ngồi gần
      webcam, chỉ thấy nửa trên) thì tỷ lệ 30% chỉ trùm lên tóc → dùng chiều cao 0,6 × bề rộng hộp.
    - Hộp `no_helmet` / kính của detector (nới 30%): chính là vị trí đầu, kể cả khi hộp người lệch.
    - Hộp `helmet` là vỏ mũ → che vùng NGAY DƯỚI mũ (mặt), không che mũ.
    - Mỗi vùng chừa `keep_top` phần trên cùng (vỏ mũ / đỉnh đầu) để vẫn thấy được có đội mũ hay không;
      `keep_top=0` = che cả đầu.
    """
    boxes = []
    for d in detections:
        x1, y1, x2, y2 = d.box
        if d.name in PERSON_CLASSES:
            h = (y2 - y1) * 0.3
            if y2 >= frame_height - edge:
                h = min(y2 - y1, max(h, CUT_HEAD_WIDTH * (x2 - x1)))
            boxes.append((x1, y1 + keep_top * h, x2, y1 + h))
        elif d.name == "helmet":
            px, hh = (x2 - x1) * HEAD_ITEM_PAD, y2 - y1
            boxes.append((x1 - px, y2 - (0.25 * hh if keep_top else hh), x2 + px, y2 + 1.2 * hh))
        elif d.name in HEAD_ITEMS:
            px, py = (x2 - x1) * HEAD_ITEM_PAD, (y2 - y1) * HEAD_ITEM_PAD
            top = y1 + KEEP_HEAD_BOX * (y2 - y1) if keep_top else y1 - py
            boxes.append((x1 - px, top, x2 + px, y2 + py))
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
