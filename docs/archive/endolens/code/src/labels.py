"""Công cụ nhãn cho EndoLens Edge: export YOLO-seg và đo đồng thuận giữa người gán.

Ba lệnh::

    python -m src.labels export <thư_mục_json_labelme> <thư_mục_ra>
    python -m src.labels sample <thư_mục_ảnh> <thư_mục_ra> --n 30 --seed 42
    python -m src.labels agree --a <nhãn_A> --b <nhãn_B> --out agreement.csv

``agree`` nhận mỗi bên là thư mục JSON labelme hoặc thư mục mask ảnh (PNG/JPG/TIF,
pixel > 127 là polyp) và ghép cặp theo tên file (bỏ phần đuôi mở rộng).
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import shutil
import statistics
import sys
from pathlib import Path

import cv2
import numpy as np

CLASS_ID = 0
LABEL = "polyp"
MASK_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
SAMPLE_SEP = "__"


# ---------------------------------------------------------------- đọc nhãn


def load_labelme(path: Path) -> tuple[int, int, list[np.ndarray], dict]:
    """Trả về (cao, rộng, danh sách polygon Nx2, cờ của ảnh)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    polys = [
        np.asarray(s["points"], dtype=np.float64)
        for s in data.get("shapes", [])
        if s.get("label") == LABEL and s.get("shape_type", "polygon") == "polygon" and len(s["points"]) >= 3
    ]
    return int(data["imageHeight"]), int(data["imageWidth"]), polys, data.get("flags") or {}


def polygons_to_mask(h: int, w: int, polys: list[np.ndarray]) -> np.ndarray:
    mask = np.zeros((h, w), dtype=np.uint8)
    for p in polys:
        cv2.fillPoly(mask, [np.round(p).astype(np.int32)], 1)
    return mask.astype(bool)


def load_mask(path: Path) -> np.ndarray:
    path = Path(path)
    if path.suffix.lower() == ".json":
        h, w, polys, _ = load_labelme(path)
        return polygons_to_mask(h, w, polys)
    img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError(f"Không đọc được mask: {path}")
    return img > 127


def stem_key(path: Path) -> str:
    """Tên ghép cặp: bỏ đuôi và tiền tố xáo trộn ``NN__`` do lệnh sample tạo ra."""
    return path.stem.split(SAMPLE_SEP, 1)[-1]


# ---------------------------------------------------------------- export YOLO


def to_yolo_lines(polys: list[np.ndarray], w: int, h: int) -> list[str]:
    lines = []
    for p in polys:
        norm = np.clip(p / [w, h], 0.0, 1.0)
        coords = " ".join(f"{v:.6f}" for v in norm.reshape(-1))
        lines.append(f"{CLASS_ID} {coords}")
    return lines


def export_yolo(src_dir: Path, out_dir: Path) -> dict:
    """Mỗi JSON → một file .txt YOLO-seg; ảnh gắn cờ ``bad_image`` bị loại."""
    labels_dir = out_dir / "labels"
    labels_dir.mkdir(parents=True, exist_ok=True)
    rows, skipped = [], []
    for jf in sorted(Path(src_dir).glob("*.json")):
        h, w, polys, flags = load_labelme(jf)
        if flags.get("bad_image"):
            skipped.append(jf.stem)
            continue
        (labels_dir / f"{stem_key(jf)}.txt").write_text("\n".join(to_yolo_lines(polys, w, h)) + ("\n" if polys else ""),
                                                          encoding="utf-8")
        rows.append({"file": stem_key(jf), "polygons": len(polys), "width": w, "height": h,
                     "difficult": int(bool(flags.get("difficult"))), "unsure": int(bool(flags.get("unsure")))})
    with open(out_dir / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["file", "polygons", "width", "height", "difficult", "unsure"])
        writer.writeheader()
        writer.writerows(rows)
    (out_dir / "classes.txt").write_text(LABEL + "\n", encoding="utf-8")
    if skipped:
        (out_dir / "skipped_bad_image.txt").write_text("\n".join(skipped) + "\n", encoding="utf-8")
    return {"exported": len(rows), "skipped": len(skipped), "polygons": sum(r["polygons"] for r in rows)}


# ---------------------------------------------------------------- chọn ảnh gán lại


def sample_for_relabel(images_dir: Path, out_dir: Path, n: int = 30, seed: int = 42) -> list[str]:
    """Chọn ngẫu nhiên n ảnh, chép sang thư mục mới với thứ tự xáo trộn (tiền tố NN__)."""
    images = sorted(p for p in Path(images_dir).iterdir() if p.suffix.lower() in IMAGE_EXTS)
    chosen = random.Random(seed).sample(images, min(n, len(images)))
    out_dir.mkdir(parents=True, exist_ok=True)
    for rank, img in enumerate(chosen):
        shutil.copy2(img, out_dir / f"{rank:02d}{SAMPLE_SEP}{img.name}")
    return [p.stem for p in chosen]


# ---------------------------------------------------------------- đồng thuận


def iou_dice(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    if a.shape != b.shape:
        b = cv2.resize(b.astype(np.uint8), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_NEAREST).astype(bool)
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    total = a.sum() + b.sum()
    if union == 0:
        return 1.0, 1.0  # cả hai cùng không có polyp → đồng thuận hoàn toàn
    return float(inter / union), float(2 * inter / total)


def _index(directory: Path) -> dict[str, Path]:
    files = [p for p in Path(directory).iterdir() if p.suffix.lower() == ".json" or p.suffix.lower() in MASK_EXTS]
    return {stem_key(p): p for p in sorted(files)}


def agreement(a_dir: Path, b_dir: Path, out_csv: Path | None = None) -> dict:
    a_idx, b_idx = _index(a_dir), _index(b_dir)
    keys = sorted(set(a_idx) & set(b_idx))
    rows = []
    for k in keys:
        iou, dice = iou_dice(load_mask(a_idx[k]), load_mask(b_idx[k]))
        rows.append({"file": k, "iou": round(iou, 4), "dice": round(dice, 4)})
    ious = [r["iou"] for r in rows]
    summary = {
        "pairs": len(rows),
        "only_in_a": len(set(a_idx) - set(b_idx)),
        "mean_iou": round(statistics.fmean(ious), 4) if ious else float("nan"),
        "median_iou": round(statistics.median(ious), 4) if ious else float("nan"),
        "std_iou": round(statistics.pstdev(ious), 4) if ious else float("nan"),
        "mean_dice": round(statistics.fmean(r["dice"] for r in rows), 4) if rows else float("nan"),
        "share_iou_ge_0_7": round(sum(i >= 0.7 for i in ious) / len(ious), 4) if ious else float("nan"),
        "below_0_5": [r["file"] for r in rows if r["iou"] < 0.5],
    }
    if out_csv:
        out_csv = Path(out_csv)
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with open(out_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["file", "iou", "dice"])
            writer.writeheader()
            writer.writerows(sorted(rows, key=lambda r: r["iou"]))
    return summary


# ---------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export nhãn YOLO-seg và đo đồng thuận giữa người gán.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_exp = sub.add_parser("export", help="labelme JSON → YOLO-seg")
    p_exp.add_argument("src", type=Path)
    p_exp.add_argument("out", type=Path)
    p_smp = sub.add_parser("sample", help="Chọn ảnh để gán lại (xáo thứ tự)")
    p_smp.add_argument("images", type=Path)
    p_smp.add_argument("out", type=Path)
    p_smp.add_argument("--n", type=int, default=30)
    p_smp.add_argument("--seed", type=int, default=42)
    p_agr = sub.add_parser("agree", help="IoU/Dice giữa hai bộ nhãn")
    p_agr.add_argument("--a", type=Path, required=True)
    p_agr.add_argument("--b", type=Path, required=True)
    p_agr.add_argument("--out", type=Path)
    args = parser.parse_args(argv)

    if args.cmd == "export":
        print(export_yolo(args.src, args.out))
    elif args.cmd == "sample":
        chosen = sample_for_relabel(args.images, args.out, args.n, args.seed)
        print(f"Đã chọn {len(chosen)} ảnh → {args.out}")
    else:
        print(json.dumps(agreement(args.a, args.b, args.out), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
