"""Chuẩn bị tập ảnh gán nhãn polypdb-vn-v1 từ phần Việt Nam (BKAI) của PolypDB.

- Chọn ngẫu nhiên có phân tầng theo chế độ ánh sáng (seed cố định).
- Đổi tên file gốc (chứa mã bệnh viện, ngày khám, số bệnh nhân) thành mã ẩn danh HMAC.
- Ảnh chạy qua ``src.anonymize`` (xóa chữ ngoài vùng ống soi, xóa metadata).
- Mask chuyên gia chép sang thư mục riêng để đo đồng thuận.
- Bảng tra tên gốc ↔ mã mới chỉ lưu trong ``data/`` (không commit).

Cách chạy::

    ANON_SALT=<bí mật> python -m src.prepare_labelset data/raw/polypdb/PolypDB/PolypDB_center_wise/BKAI
"""

from __future__ import annotations

import argparse
import csv
import random
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

from src import anonymize as an

PLAN = {"WLI": 85, "BLI": 5, "FICE": 5, "LCI": 5}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}


def pick(center_dir: Path, plan: dict[str, int], seed: int) -> list[tuple[str, Path, Path]]:
    rng = random.Random(seed)
    chosen = []
    for modality, n in plan.items():
        img_dir, mask_dir = center_dir / modality / "images", center_dir / modality / "masks"
        masks = {p.stem: p for p in mask_dir.iterdir() if p.suffix.lower() in IMAGE_EXTS}
        pairs = sorted((p, masks[p.stem]) for p in img_dir.iterdir()
                       if p.suffix.lower() in IMAGE_EXTS and p.stem in masks)
        chosen += [(modality, img, mask) for img, mask in rng.sample(pairs, n)]
    return chosen


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Chuẩn bị tập ảnh gán nhãn polypdb-vn-v1.")
    parser.add_argument("center_dir", type=Path, help="Thư mục BKAI trong PolypDB_center_wise")
    parser.add_argument("--name", default="polypdb-vn-v1")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    salt = an.get_salt()
    images_out = Path("data/anon") / args.name / "images"
    masks_out = Path("data/raw") / args.name / "expert_masks"
    private = Path("data/raw") / args.name / "id_map.csv"
    public = Path("labels") / args.name / "selection.csv"
    for d in (images_out, masks_out, private.parent, public.parent):
        d.mkdir(parents=True, exist_ok=True)

    rows, warn = [], []
    for modality, img, mask in pick(args.center_dir, PLAN, args.seed):
        new_id = f"vn-{modality.lower()}-{an.pseudonym(img.stem, salt)[5:15]}"
        an.anonymize_image_file(img, images_out / f"{new_id}.jpg")
        shutil.copy2(mask, masks_out / f"{new_id}{mask.suffix.lower()}")
        # Kiểm tra: phần polyp của chuyên gia không bị tô đen khi xóa viền
        expert = cv2.imread(str(mask), cv2.IMREAD_GRAYSCALE) > 127
        fov = an.find_fov_mask(cv2.imread(str(img))[:, :, ::-1])
        lost = float((expert & ~fov).sum() / max(expert.sum(), 1))
        if lost > 0.01:
            warn.append((new_id, round(lost, 3)))
        rows.append({"id": new_id, "modality": modality, "original": img.name, "polyp_outside_fov": round(lost, 4)})

    with open(private, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "modality", "original", "polyp_outside_fov"])
        w.writeheader()
        w.writerows(rows)
    with open(public, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "modality"])
        w.writeheader()
        w.writerows({"id": r["id"], "modality": r["modality"]} for r in rows)

    print(f"Đã chuẩn bị {len(rows)} ảnh → {images_out}")
    for new_id, lost in warn:
        print(f"  Cảnh báo: {new_id} có {lost:.1%} vùng polyp nằm ngoài vùng ống soi phát hiện được")
    return 0


if __name__ == "__main__":
    sys.exit(main())
