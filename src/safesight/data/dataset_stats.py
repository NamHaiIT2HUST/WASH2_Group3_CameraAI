"""Thống kê một dataset định dạng YOLO (images/<split>, labels/<split>).

Kết quả: số ảnh, ảnh không có đối tượng, dòng nhãn lỗi, số đối tượng và số ảnh chứa từng lớp,
phân bố kích thước hộp (nhỏ < 32², vừa < 96², lớn – theo quy ước COCO, tính trên pixel ảnh gốc).
Xuất `stats.md`, `stats.json` và `samples.jpg` (lưới ảnh mẫu có vẽ nhãn).

    python -m src.safesight.data.dataset_stats data/raw/construction-ppe \
        --names configs/data/construction-ppe.yaml --out runs/stats/construction-ppe
"""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from dataclasses import dataclass, field, fields
from pathlib import Path

import cv2
import numpy as np
import yaml
from PIL import Image

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SMALL, MEDIUM = 32**2, 96**2


@dataclass
class SplitStats:
    images: int = 0
    empty_images: int = 0
    missing_label_files: int = 0
    bad_lines: int = 0
    instances: Counter = field(default_factory=Counter)
    images_with: Counter = field(default_factory=Counter)
    sizes: Counter = field(default_factory=Counter)  # small / medium / large

    def to_dict(self) -> dict:
        return {f.name: dict(v) if isinstance(v := getattr(self, f.name), Counter) else v for f in fields(self)}


def load_names(path: str | Path) -> list[str]:
    """Đọc danh sách tên lớp từ file data.yaml (dạng dict {id: tên} hoặc list)."""
    names = yaml.safe_load(Path(path).read_text(encoding="utf-8"))["names"]
    if isinstance(names, dict):
        return [names[k] for k in sorted(names)]
    return list(names)


def parse_label_file(path: Path, num_classes: int) -> tuple[list[tuple[int, float, float, float, float]], int]:
    """Đọc file nhãn YOLO. Trả về (các hộp hợp lệ, số dòng lỗi)."""
    boxes, bad = [], 0
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if not parts:
            continue
        try:
            cls = int(parts[0])
            xc, yc, w, h = map(float, parts[1:5])
            ok = len(parts) == 5 and 0 <= cls < num_classes and all(0 <= v <= 1 for v in (xc, yc, w, h)) and w > 0 and h > 0
        except ValueError:
            ok = False
        if ok:
            boxes.append((cls, xc, yc, w, h))
        else:
            bad += 1
    return boxes, bad


def find_splits(root: Path) -> list[str]:
    images = root / "images"
    if not images.is_dir():
        raise FileNotFoundError(f"Không thấy thư mục {images}")
    return sorted(p.name for p in images.iterdir() if p.is_dir())


def list_images(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.suffix.lower() in IMAGE_EXTS)


def compute_stats(root: str | Path, names: list[str]) -> dict[str, SplitStats]:
    root = Path(root)
    result = {}
    for split in find_splits(root):
        st = SplitStats()
        for img in list_images(root / "images" / split):
            st.images += 1
            label = root / "labels" / split / img.relative_to(root / "images" / split).with_suffix(".txt")
            if not label.exists():
                st.missing_label_files += 1
                st.empty_images += 1
                continue
            boxes, bad = parse_label_file(label, len(names))
            st.bad_lines += bad
            if not boxes:
                st.empty_images += 1
                continue
            with Image.open(img) as im:
                width, height = im.size
            for cls in {b[0] for b in boxes}:
                st.images_with[names[cls]] += 1
            for cls, _, _, w, h in boxes:
                st.instances[names[cls]] += 1
                area = w * width * h * height
                st.sizes["small" if area < SMALL else "medium" if area < MEDIUM else "large"] += 1
        result[split] = st
    return result


def to_markdown(stats: dict[str, SplitStats], names: list[str]) -> str:
    splits = list(stats)
    lines = ["| Chỉ số | " + " | ".join(splits) + " |", "|---|" + "---|" * len(splits)]
    for label, key in [("Số ảnh", "images"), ("Ảnh không có đối tượng", "empty_images"),
                       ("Thiếu file nhãn", "missing_label_files"), ("Dòng nhãn lỗi", "bad_lines")]:
        lines.append(f"| {label} | " + " | ".join(str(getattr(stats[s], key)) for s in splits) + " |")

    lines += ["", "| Lớp | " + " | ".join(f"{s}: đối tượng / ảnh" for s in splits) + " |",
              "|---|" + "---|" * len(splits)]
    for name in names:
        lines.append(f"| `{name}` | " + " | ".join(f"{stats[s].instances[name]} / {stats[s].images_with[name]}" for s in splits) + " |")

    lines += ["", "| Kích thước hộp | " + " | ".join(splits) + " |", "|---|" + "---|" * len(splits)]
    for size, label in [("small", "Nhỏ (< 32×32 px)"), ("medium", "Vừa"), ("large", "Lớn (≥ 96×96 px)")]:
        lines.append(f"| {label} | " + " | ".join(str(stats[s].sizes[size]) for s in splits) + " |")
    return "\n".join(lines) + "\n"


def render_grid(root: str | Path, names: list[str], split: str, n: int = 16, tile: int = 320, seed: int = 0) -> np.ndarray:
    """Lưới ảnh mẫu có vẽ hộp + tên lớp, để kiểm tra nhãn bằng mắt."""
    root = Path(root)
    imgs = list_images(root / "images" / split)
    random.Random(seed).shuffle(imgs)
    imgs = imgs[:n]
    cols = 4
    rows = max(1, (len(imgs) + cols - 1) // cols)
    grid = np.full((rows * tile, cols * tile, 3), 255, np.uint8)
    for i, path in enumerate(imgs):
        img = cv2.imread(str(path))
        if img is None:
            continue
        h, w = img.shape[:2]
        label = root / "labels" / split / path.relative_to(root / "images" / split).with_suffix(".txt")
        if label.exists():
            for cls, xc, yc, bw, bh in parse_label_file(label, len(names))[0]:
                x1, y1 = int((xc - bw / 2) * w), int((yc - bh / 2) * h)
                x2, y2 = int((xc + bw / 2) * w), int((yc + bh / 2) * h)
                color = (0, 0, 255) if names[cls].startswith("no_") else (0, 170, 0)
                cv2.rectangle(img, (x1, y1), (x2, y2), color, max(2, w // 300))
                cv2.putText(img, names[cls], (x1, max(15, y1 - 4)), cv2.FONT_HERSHEY_SIMPLEX, max(0.5, w / 1200), color, 2)
        scale = tile / max(h, w)
        small = cv2.resize(img, (int(w * scale), int(h * scale)))
        r, c = divmod(i, cols)
        grid[r * tile:r * tile + small.shape[0], c * tile:c * tile + small.shape[1]] = small
    return grid


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Thống kê dataset YOLO")
    ap.add_argument("root", help="Thư mục dataset có images/ và labels/")
    ap.add_argument("--names", default="configs/data/construction-ppe.yaml", help="data.yaml chứa tên lớp")
    ap.add_argument("--out", required=True, help="Thư mục ghi stats.md, stats.json, samples.jpg")
    ap.add_argument("--samples-split", default=None, help="Split dùng để vẽ lưới mẫu (mặc định: split đầu tiên)")
    args = ap.parse_args(argv)

    names = load_names(args.names)
    stats = compute_stats(args.root, names)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    md = to_markdown(stats, names)
    (out / "stats.md").write_text(md, encoding="utf-8")
    (out / "stats.json").write_text(json.dumps({s: v.to_dict() for s, v in stats.items()}, ensure_ascii=False, indent=2), encoding="utf-8")
    split = args.samples_split or next(iter(stats))
    cv2.imwrite(str(out / "samples.jpg"), render_grid(args.root, names, split))
    print(md)
    print(f"Đã ghi kết quả vào {out}")


if __name__ == "__main__":
    main()
