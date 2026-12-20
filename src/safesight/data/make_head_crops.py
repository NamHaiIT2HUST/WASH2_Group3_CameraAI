"""Tạo tập ảnh vùng đầu 2 lớp (helmet / no_helmet) cho bộ phân loại head-check.

Định dạng thư mục của Ultralytics classify: <out>/{train,val,test}/{helmet,no_helmet}/*.jpg

Nguồn (đều dùng không gian lớp Construction-PPE: helmet = 0, no_helmet = 6):
  - Construction-PPE  train → train, val → val
  - SH17 đã chuyển đổi (convert_sh17.py, chia theo nhiếp ảnh gia)  train → train (≈10% → val), test → test
    SH17 có rất nhiều đầu đội mũ thường / khăn trùm / tóc → "mẫu âm khó" cho lớp no_helmet.

Lưu ý: nhãn mũ của SH17 thiếu ~12% (kiểm tra A3) → một phần no_helmet thực ra có mũ (nhiễu nhãn đã biết).

    python -m src.safesight.data.make_head_crops --cppe data/raw/construction-ppe --sh17 data/raw/sh17-cppe \
        --out data/raw/head-crops
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import cv2

from ..head_check import square_crop
from .dataset_stats import list_images, parse_label_file

CLASS_IDS = {0: "helmet", 6: "no_helmet"}  # id trong không gian lớp Construction-PPE
NUM_CLASSES = 12


def to_val(stem: str, frac: float) -> bool:
    """Chọn ổn định ~`frac` ảnh làm val theo hash tên file."""
    return int(hashlib.md5(stem.encode()).hexdigest(), 16) % 1000 < frac * 1000


def collect(root: Path, split: str, out_split) -> list[tuple[str, Path, tuple, str]]:
    """Trả về các tác vụ cắt (split đích, ảnh, hộp chuẩn hóa, lớp). `out_split` là tên split hoặc hàm(stem)."""
    tasks = []
    img_dir, lbl_dir = root / "images" / split, root / "labels" / split
    for img in list_images(img_dir):
        label = lbl_dir / f"{img.stem}.txt"
        if not label.exists():
            continue
        target = out_split(img.stem) if callable(out_split) else out_split
        for cls, xc, yc, w, h in parse_label_file(label, NUM_CLASSES)[0]:
            if cls in CLASS_IDS:
                tasks.append((target, img, (xc, yc, w, h), CLASS_IDS[cls]))
    return tasks


def balance(tasks: list, max_neg_ratio: float, seed: int) -> list:
    """Giới hạn số no_helmet ≤ max_neg_ratio × số helmet trong từng split (không áp dụng cho test)."""
    by_split = defaultdict(list)
    for t in tasks:
        by_split[t[0]].append(t)
    out, rng = [], random.Random(seed)
    for split, items in by_split.items():
        pos = [t for t in items if t[3] == "helmet"]
        neg = [t for t in items if t[3] == "no_helmet"]
        limit = int(max_neg_ratio * len(pos))
        if split != "test" and len(neg) > limit > 0:
            neg = rng.sample(neg, limit)
        out += pos + neg
    return out


def write(tasks: list, out: Path, size: int, margin: float, min_side: float) -> Counter:
    counts = Counter()
    by_img = defaultdict(list)
    for t in tasks:
        by_img[t[1]].append(t)
    for img_path, items in by_img.items():
        img = cv2.imread(str(img_path))
        if img is None:
            continue
        h, w = img.shape[:2]
        for i, (split, _, (xc, yc, bw, bh), cls) in enumerate(items):
            box = ((xc - bw / 2) * w, (yc - bh / 2) * h, (xc + bw / 2) * w, (yc + bh / 2) * h)
            if min(box[2] - box[0], box[3] - box[1]) < min_side:
                counts[(split, "bỏ qua (quá nhỏ)")] += 1
                continue
            d = out / split / cls
            d.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(d / f"{img_path.stem}_{i}.jpg"), square_crop(img, box, margin, size))
            counts[(split, cls)] += 1
    return counts


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Tạo tập ảnh vùng đầu helmet / no_helmet")
    ap.add_argument("--cppe", default="data/raw/construction-ppe")
    ap.add_argument("--sh17", default="data/raw/sh17-cppe")
    ap.add_argument("--out", default="data/raw/head-crops")
    ap.add_argument("--size", type=int, default=128)
    ap.add_argument("--margin", type=float, default=0.3)
    ap.add_argument("--min-side", type=float, default=12, help="Bỏ đầu nhỏ hơn số pixel này")
    ap.add_argument("--max-neg-ratio", type=float, default=2.0, help="no_helmet tối đa = tỷ lệ này × helmet (train/val)")
    ap.add_argument("--val-frac", type=float, default=0.1)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)

    cppe, sh17, out = Path(args.cppe), Path(args.sh17), Path(args.out)
    tasks = collect(cppe, "train", "train") + collect(cppe, "val", "val")
    tasks += collect(sh17, "train", lambda s: "val" if to_val(s, args.val_frac) else "train")
    tasks += collect(sh17, "test", "test")
    tasks = balance(tasks, args.max_neg_ratio, args.seed)
    counts = write(tasks, out, args.size, args.margin, args.min_side)

    out.mkdir(parents=True, exist_ok=True)
    report = {f"{s}/{c}": n for (s, c), n in sorted(counts.items())}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
