"""Khai thác MẪU ÂM KHÓ cho head-check (issue #48 – mũ thường bị coi là mũ bảo hộ, bỏ sót 15,6%).

Đầu `no_helmet` của SH17-train (chỉ phần fit – không lấy val theo nhiếp ảnh gia, không bao giờ lấy test) mà head-check
hiện tại cho xác suất có mũ ≥ `--min-prob` là các ca nó đang nhầm: phần lớn là mũ thường, mũ len, mũ trùm…
NHƯNG nhãn SH17 nhiễu (~5% đầu "không mũ" thật ra có mũ bảo hộ – A6) và lỗi nhãn tập trung đúng ở nhóm này →
phải xem bằng mắt trước khi dùng:

    python -m src.safesight.data.mine_hard_heads sheets   # ảnh lưới + review.csv (cột keep: 1 = mẫu âm thật, 0 = có mũ BH)
    python -m src.safesight.data.mine_hard_heads build    # head-crops-v2 = head-crops + mẫu âm khó đã duyệt (×`--repeat`)

Ảnh lưới chứa mặt người (ảnh SH17) → chỉ lưu trong `runs/`, không commit.
"""

from __future__ import annotations

import argparse
import csv
import shutil
from pathlib import Path

import cv2
import numpy as np

OUT = Path("runs/hard-heads")


def candidates(sh17: Path, head_weights: str, min_prob: float, device=None, min_side: float = 24):
    from ..head_check import HeadClassifier, square_crop
    from .dataset_stats import parse_label_file

    clf = HeadClassifier(head_weights, device=device)
    fit = [sh17 / line[2:] for line in (sh17 / "train_fit.txt").read_text(encoding="utf-8").split()]
    rows = []
    for path in fit:
        label = path.parent.parent.parent / "labels" / path.parent.name / f"{path.stem}.txt"
        if not label.exists():
            continue
        boxes = []
        img = None
        for c, x, y, bw, bh in parse_label_file(label, 12)[0]:
            if c != 6:  # no_helmet
                continue
            if img is None:
                img = cv2.imread(str(path))
                if img is None:
                    break
                h, w = img.shape[:2]
            box = ((x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h)
            if min(box[2] - box[0], box[3] - box[1]) >= min_side:
                boxes.append(box)
        if not boxes or img is None:
            continue
        crops = [square_crop(img, b, 0.3, clf.imgsz) for b in boxes]
        for k, (b, p, crop) in enumerate(zip(boxes, clf.prob_helmet(crops), crops)):
            if p >= min_prob:
                rows.append({"id": f"{path.stem}_{k}", "image": str(path), "prob": round(float(p), 3), "crop": crop})
    return rows


def cmd_sheets(args) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = sorted(candidates(Path(args.sh17), args.head, args.min_prob, args.device), key=lambda r: -r["prob"])
    (OUT / "crops").mkdir(exist_ok=True)
    per, cols, tile = 56, 8, 128
    for s in range(0, len(rows), per):
        sheet = np.full((7 * (tile + 18), cols * tile, 3), 30, np.uint8)
        for k, r in enumerate(rows[s:s + per]):
            rr, cc = divmod(k, cols)
            sheet[rr * (tile + 18) + 18: rr * (tile + 18) + 18 + tile, cc * tile:(cc + 1) * tile] = r["crop"]
            cv2.putText(sheet, str(s + k), (cc * tile + 4, rr * (tile + 18) + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                        (0, 255, 255), 1, cv2.LINE_AA)
        cv2.imwrite(str(OUT / f"sheet-{s // per + 1:02d}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
    for i, r in enumerate(rows):
        cv2.imwrite(str(OUT / "crops" / f"{i:04d}.jpg"), r["crop"])
    with open(OUT / "review.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["idx", "id", "prob", "keep"])
        for i, r in enumerate(rows):
            w.writerow([i, r["id"], r["prob"], ""])
    print(f"{len(rows)} đầu no_helmet bị head-check cho p(mũ) ≥ {args.min_prob} → {OUT}/sheet-*.jpg, review.csv")


def cmd_build(args) -> None:
    rows = list(csv.DictReader(open(OUT / "review.csv", encoding="utf-8")))
    keep = [r for r in rows if r["keep"].strip() == "1"]
    if not keep:
        raise SystemExit("Chưa có dòng nào keep = 1 trong review.csv")
    src, dst = Path(args.head_crops), Path(args.out)
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("*.cache"))
    (dst / "train" / "no_helmet").mkdir(parents=True, exist_ok=True)
    for r in keep:
        for k in range(args.repeat):
            shutil.copy(OUT / "crops" / f"{int(r['idx']):04d}.jpg", dst / "train" / "no_helmet" / f"hard-{r['id']}-{k}.jpg")
    removed = len(rows) - len(keep)
    print(f"Đã thêm {len(keep)} mẫu âm khó × {args.repeat} vào {dst}/train/no_helmet "
          f"(bỏ {removed} ca thật ra có mũ bảo hộ / không rõ)")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Khai thác mẫu âm khó cho head-check")
    ap.add_argument("command", choices=("sheets", "build"))
    ap.add_argument("--sh17", default="data/raw/sh17-cppe")
    ap.add_argument("--head", default="models/head-check.pt")
    ap.add_argument("--min-prob", type=float, default=0.30)
    ap.add_argument("--device", default=None)
    ap.add_argument("--head-crops", default="data/raw/head-crops")
    ap.add_argument("--out", default="data/raw/head-crops-v2")
    ap.add_argument("--repeat", type=int, default=3, help="Nhân bản mỗi mẫu âm khó (tăng trọng số khi huấn luyện)")
    args = ap.parse_args(argv)
    cmd_sheets(args) if args.command == "sheets" else cmd_build(args)


if __name__ == "__main__":
    main()
