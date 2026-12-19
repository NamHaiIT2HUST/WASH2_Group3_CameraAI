"""Chuyển SH17 sang không gian lớp Construction-PPE và chia train/test THEO NHIẾP ẢNH GIA.

Vì sao:
- Mô hình v0.1 học trên Construction-PPE (công trường). SH17 là ảnh nhà máy từ Pexels → tập test khác miền.
- Cách chia chính thức của SH17 có ~92% ảnh val trùng nhiếp ảnh gia với train (rò rỉ). Ở đây mọi ảnh
  của một nhiếp ảnh gia nằm trọn trong một tập (mã lấy từ `meta-data/<ảnh>.json`).

Ánh xạ lớp (SH17 → Construction-PPE):
    person → Person · helmet → helmet · safety-vest → vest · gloves → gloves
    head không có helmet đè lên (≥ 30% diện tích đầu) → no_helmet   (suy ra, SH17 không có lớp no_helmet)
    các lớp khác (glasses, hands, shoes, face, ...) bị bỏ: không tương đương lớp của dự án
Lưu ý: SH17 KHÔNG gán nhãn boots, goggles, forklift, no_vest, no_gloves, no_goggle, no_boots →
chỉ đánh giá được person, helmet, no_helmet, vest, gloves.

Ảnh gốc rất lớn (tới 8192 px) → thu nhỏ cạnh dài về `--max-side` (mặc định 1280), xoay theo EXIF, bỏ metadata.

    python -m src.safesight.data.convert_sh17 data/raw/sh17 --out data/raw/sh17-cppe
"""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageOps

from .dataset_stats import IMAGE_EXTS, parse_label_file

SH17_NAMES = ["person", "ear", "ear-mufs", "face", "face-guard", "face-mask-medical", "foot", "tools", "glasses",
              "gloves", "helmet", "hands", "head", "medical-suit", "shoes", "safety-suit", "safety-vest"]
CPPE_NAMES = ["helmet", "gloves", "vest", "boots", "goggles", "Person", "no_helmet", "no_goggle", "no_gloves",
              "no_boots", "forklift", "no_vest"]
DIRECT = {"person": "Person", "helmet": "helmet", "safety-vest": "vest", "gloves": "gloves"}
HEAD_COVER = 0.3  # tỷ lệ diện tích đầu bị mũ đè lên để coi là "đang đội mũ"

Box = tuple[float, float, float, float]  # xc, yc, w, h (chuẩn hóa)


def _xyxy(b: Box) -> tuple[float, float, float, float]:
    xc, yc, w, h = b
    return xc - w / 2, yc - h / 2, xc + w / 2, yc + h / 2


def covered_fraction(head: Box, helmet: Box) -> float:
    """Tỷ lệ diện tích hộp đầu nằm trong hộp mũ."""
    a, b = _xyxy(head), _xyxy(helmet)
    iw = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    area = head[2] * head[3]
    return iw * ih / area if area > 0 else 0.0


def map_labels(boxes: list[tuple[int, float, float, float, float]]) -> list[tuple[int, Box]]:
    """Nhãn SH17 → nhãn Construction-PPE (id lớp theo CPPE_NAMES)."""
    out = []
    helmets = [b[1:] for b in boxes if SH17_NAMES[b[0]] == "helmet"]
    for cls, *box in boxes:
        name = SH17_NAMES[cls]
        if name in DIRECT:
            out.append((CPPE_NAMES.index(DIRECT[name]), tuple(box)))
        elif name == "head" and not any(covered_fraction(tuple(box), h) >= HEAD_COVER for h in helmets):
            out.append((CPPE_NAMES.index("no_helmet"), tuple(box)))
    return out


def photographer_split(groups: dict[str, list[str]], test_frac: float = 0.2, max_group_frac: float = 0.03,
                       seed: int = 0) -> tuple[list[str], list[str]]:
    """Chia theo nhóm (nhiếp ảnh gia). Nhóm quá lớn (> max_group_frac tổng ảnh) luôn vào train
    để tập test đa dạng, không bị một người chụp chi phối."""
    total = sum(len(v) for v in groups.values())
    keys = sorted(groups)
    random.Random(seed).shuffle(keys)
    test, train = [], []
    for k in keys:
        imgs = groups[k]
        if len(test) < test_frac * total and len(imgs) <= max_group_frac * total:
            test += imgs
        else:
            train += imgs
    return sorted(train), sorted(test)


def load_groups(root: Path, stems: list[str]) -> dict[str, list[str]]:
    groups = defaultdict(list)
    for s in stems:
        meta = root / "meta-data" / f"{s}.json"
        pid = None
        if meta.exists():
            pid = json.loads(meta.read_text(encoding="utf-8")).get("photographer_id")
        groups[f"p{pid}" if pid is not None else f"img-{s}"].append(s)
    return dict(groups)


def save_image(src: Path, dst: Path, max_side: int) -> None:
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        im.save(dst, "JPEG", quality=92)  # không truyền exif → không giữ metadata


def convert(root: str | Path, out: str | Path, max_side: int = 1280, test_frac: float = 0.2, seed: int = 0) -> dict:
    root, out = Path(root), Path(out)
    images = {p.stem: p for p in (root / "images").iterdir() if p.suffix.lower() in IMAGE_EXTS}
    groups = load_groups(root, sorted(images))
    train, test = photographer_split(groups, test_frac=test_frac, seed=seed)

    report = {"images": len(images), "photographers": len(groups), "train": len(train), "test": len(test),
              "instances": {"train": Counter(), "test": Counter()}}
    for split, stems in (("train", train), ("test", test)):
        (out / "images" / split).mkdir(parents=True, exist_ok=True)
        (out / "labels" / split).mkdir(parents=True, exist_ok=True)
        for i, s in enumerate(stems, 1):
            label = root / "labels" / f"{s}.txt"
            boxes = parse_label_file(label, len(SH17_NAMES))[0] if label.exists() else []
            mapped = map_labels(boxes)
            dst = out / "images" / split / f"{s}.jpg"
            if not dst.exists():
                save_image(images[s], dst, max_side)
            (out / "labels" / split / f"{s}.txt").write_text(
                "".join(f"{c} {x:.6f} {y:.6f} {w:.6f} {h:.6f}\n" for c, (x, y, w, h) in mapped), encoding="utf-8")
            report["instances"][split].update(CPPE_NAMES[c] for c, _ in mapped)
            if i % 500 == 0:
                print(f"  {split}: {i}/{len(stems)}")
        (out / f"{split}_photographers.txt").write_text(
            "\n".join(sorted(k for k, v in groups.items() if v[0] in set(stems))) + "\n", encoding="utf-8")
    report["instances"] = {k: dict(v) for k, v in report["instances"].items()}
    (out / "conversion_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Chuyển SH17 sang lớp Construction-PPE, chia theo nhiếp ảnh gia")
    ap.add_argument("root", help="Thư mục SH17 gốc (images/, labels/, meta-data/)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-side", type=int, default=1280)
    ap.add_argument("--test-frac", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    rep = convert(args.root, args.out, args.max_side, args.test_frac, args.seed)
    print(json.dumps(rep, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
