"""Thư viện ca sai: so dự đoán với nhãn, lưu ảnh có chú thích các lỗi để phân tích nguyên nhân.

Loại lỗi (IoU ≥ 0,5):
  - `bỏ sót`   : nhãn không có dự đoán nào khớp (cùng lớp)
  - `báo nhầm` : dự đoán (đủ ngưỡng) không khớp nhãn nào
  - `nhầm lớp` : dự đoán khớp vị trí một nhãn nhưng sai lớp (ví dụ helmet ↔ no_helmet)

Ảnh được chọn theo số lỗi ở các lớp quan trọng (`--focus`); vùng đầu người được làm mờ trước khi lưu.

    python -m src.safesight.data.error_gallery --weights models/v0.1-s.pt \
        --data configs/data/sh17-cppe.yaml --out runs/errors/v0.1-s-sh17 --top 20
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from ..privacy import head_box, pixelate_regions
from .dataset_stats import list_images, parse_label_file

Box = tuple[float, float, float, float]  # x1, y1, x2, y2 (pixel)


@dataclass(frozen=True)
class Error:
    kind: str          # "bỏ sót" | "báo nhầm" | "nhầm lớp"
    gt: str | None
    pred: str | None
    conf: float | None
    box: Box


def iou(a: Box, b: Box) -> float:
    iw = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = iw * ih
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def match(gts: list[tuple[str, Box]], preds: list[tuple[str, float, Box]], thr: float = 0.5) -> list[Error]:
    """Ghép tham lam theo độ tin cậy giảm dần: ưu tiên cùng lớp, sau đó mới xét nhầm lớp."""
    errors, used_gt = [], set()
    unmatched_preds = []
    for name, conf, box in sorted(preds, key=lambda p: -p[1]):
        best, best_iou = None, thr
        for i, (g, gbox) in enumerate(gts):
            if i not in used_gt and g == name and (v := iou(box, gbox)) >= best_iou:
                best, best_iou = i, v
        if best is None:
            unmatched_preds.append((name, conf, box))
        else:
            used_gt.add(best)
    for name, conf, box in unmatched_preds:
        cand = [(iou(box, gbox), i) for i, (g, gbox) in enumerate(gts) if i not in used_gt]
        v, i = max(cand, default=(0.0, None))
        if i is not None and v >= thr:
            used_gt.add(i)
            errors.append(Error("nhầm lớp", gts[i][0], name, conf, box))
        else:
            errors.append(Error("báo nhầm", None, name, conf, box))
    errors += [Error("bỏ sót", g, None, None, gbox) for i, (g, gbox) in enumerate(gts) if i not in used_gt]
    return errors


def load_gt(label: Path, names: list[str], w: int, h: int) -> list[tuple[str, Box]]:
    if not label.exists():
        return []
    return [(names[c], ((xc - bw / 2) * w, (yc - bh / 2) * h, (xc + bw / 2) * w, (yc + bh / 2) * h))
            for c, xc, yc, bw, bh in parse_label_file(label, len(names))[0]]


COLORS = {"bỏ sót": (0, 140, 255), "báo nhầm": (40, 40, 220), "nhầm lớp": (220, 40, 220)}


def error_label(e: Error) -> str:
    if e.kind == "bỏ sót":
        return f"bỏ sót {e.gt}"
    if e.kind == "báo nhầm":
        return f"báo nhầm {e.pred} {e.conf:.2f}"
    return f"{e.gt} → {e.pred} {e.conf:.2f}"


def annotate(img: np.ndarray, gts: list[tuple[str, Box]], errors: list[Error]) -> np.ndarray:
    from ..draw import _put_texts

    img = pixelate_regions(img, [head_box(b) for n, b in gts if n.lower() == "person"])
    texts = []
    scale = max(0.6, img.shape[1] / 1280)
    for e in errors:
        x1, y1, x2, y2 = (int(v) for v in e.box)
        cv2.rectangle(img, (x1, y1), (x2, y2), COLORS[e.kind], max(2, int(3 * scale)))
        label = error_label(e)
        texts.append((label, (x1, max(0, y1 - int(22 * scale))), int(18 * scale), COLORS[e.kind]))
    return _put_texts(img, texts)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Thư viện ca sai của mô hình")
    ap.add_argument("--weights", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--conf", type=float, default=0.35)
    ap.add_argument("--focus", nargs="+", default=["no_helmet", "helmet", "Person", "vest", "no_vest"])
    ap.add_argument("--device", default=None)
    args = ap.parse_args(argv)

    from ultralytics import YOLO
    from ultralytics.data.utils import check_det_dataset

    data = check_det_dataset(args.data)
    split = "test" if data.get("test") else "val"
    names = [data["names"][i] for i in sorted(data["names"])]
    img_dir = Path(data[split])
    model = YOLO(args.weights)

    per_image, totals = [], Counter()
    for path in list_images(img_dir):
        img = cv2.imread(str(path))
        if img is None:
            continue
        h, w = img.shape[:2]
        gts = load_gt(img_dir.parent.parent / "labels" / img_dir.name / f"{path.stem}.txt", names, w, h)
        r = model.predict(img, conf=args.conf, verbose=False, device=args.device)[0]
        preds = [(r.names[int(c)], float(s), tuple(map(float, b)))
                 for b, s, c in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy(), r.boxes.cls.cpu().numpy())]
        errors = match(gts, preds)
        for e in errors:
            totals[(e.kind, e.gt or e.pred)] += 1
        score = sum(1 for e in errors if (e.gt or e.pred) in args.focus)
        if score:
            per_image.append((score, path, gts, errors))

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    per_image.sort(key=lambda t: -t[0])
    with open(out / "errors.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["image", "kind", "gt", "pred", "conf"])
        for rank, (score, path, gts, errors) in enumerate(per_image[: args.top], 1):
            img = annotate(cv2.imread(str(path)), gts, errors)
            cv2.imwrite(str(out / f"{rank:02d}_{path.stem}.jpg"), img)
            for e in errors:
                wr.writerow([path.name, e.kind, e.gt, e.pred, "" if e.conf is None else f"{e.conf:.3f}"])

    lines = ["| Loại lỗi | Lớp | Số lượng |", "|---|---|---|"]
    lines += [f"| {k} | `{c}` | {n} |" for (k, c), n in sorted(totals.items(), key=lambda t: -t[1])]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nĐã lưu {min(args.top, len(per_image))} ảnh lỗi (đã làm mờ đầu) vào {out}")


if __name__ == "__main__":
    main()
