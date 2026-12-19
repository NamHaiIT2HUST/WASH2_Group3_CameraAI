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


def labeled_classes(label_dir: Path, names: list[str]) -> set[str]:
    """Các lớp thực sự có nhãn trong tập (lớp không bao giờ được gán nhãn thì dự đoán của nó không thể chấm)."""
    found = set()
    for f in label_dir.glob("*.txt"):
        found |= {names[b[0]] for b in parse_label_file(f, len(names))[0]}
    return found


def keep_for_ranking(e: Error, min_side: float) -> bool:
    """Bỏ lỗi trên vật quá nhỏ (người tí hon ở ảnh chụp toàn cảnh) khỏi việc xếp hạng ảnh."""
    x1, y1, x2, y2 = e.box
    return min(x2 - x1, y2 - y1) >= min_side


def save_crops(img: np.ndarray, path: Path, errors: list[Error], cls: str, out: Path, start: int, margin: float = 0.6) -> int:
    """Cắt riêng từng ca lỗi liên quan tới `cls` (kèm vùng xung quanh) để kiểm tra nhãn bằng mắt."""
    h, w = img.shape[:2]
    n = start
    for e in errors:
        if cls not in (e.gt, e.pred):
            continue
        x1, y1, x2, y2 = e.box
        mx, my = (x2 - x1) * margin, (y2 - y1) * margin
        crop = img[max(0, int(y1 - my)):min(h, int(y2 + my)), max(0, int(x1 - mx)):min(w, int(x2 + mx))].copy()
        if crop.size == 0:
            continue
        cx1, cy1 = int(x1 - max(0, int(x1 - mx))), int(y1 - max(0, int(y1 - my)))
        cv2.rectangle(crop, (cx1, cy1), (cx1 + int(x2 - x1), cy1 + int(y2 - y1)), COLORS[e.kind], 2)
        crop = cv2.resize(crop, (256, int(256 * crop.shape[0] / crop.shape[1])))
        n += 1
        cv2.imwrite(str(out / f"{n:03d}_{e.kind.replace(' ', '-')}_{error_label(e).replace(' ', '_').replace('→', 'to')}_{path.stem}.jpg"), crop)
    return n


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Thư viện ca sai của mô hình")
    ap.add_argument("--weights", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--conf", type=float, default=0.35)
    ap.add_argument("--focus", nargs="+", default=["no_helmet", "helmet", "Person", "vest"])
    ap.add_argument("--min-side", type=float, default=24, help="Cạnh nhỏ nhất (pixel) để lỗi được tính khi xếp hạng ảnh")
    ap.add_argument("--audit", default=None, help="Lưu crop từng ca lỗi của lớp này vào <out>/audit-<lớp> (KHÔNG làm mờ, "
                    "chỉ dùng nội bộ để kiểm tra nhãn – thư mục runs/ không được commit)")
    ap.add_argument("--audit-max", type=int, default=60)
    ap.add_argument("--device", default=None)
    args = ap.parse_args(argv)

    from ultralytics import YOLO
    from ultralytics.data.utils import check_det_dataset

    data = check_det_dataset(args.data)
    split = "test" if data.get("test") else "val"
    names = [data["names"][i] for i in sorted(data["names"])]
    img_dir = Path(data[split])
    label_dir = img_dir.parent.parent / "labels" / img_dir.name
    gradable = labeled_classes(label_dir, names)
    print(f"Lớp có nhãn trong tập (chỉ chấm các lớp này): {sorted(gradable)}")
    model = YOLO(args.weights)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    audit_dir = out / f"audit-{args.audit}" if args.audit else None
    if audit_dir:
        audit_dir.mkdir(exist_ok=True)
    n_audit = 0

    per_image, totals, all_rows = [], Counter(), []
    for path in list_images(img_dir):
        img = cv2.imread(str(path))
        if img is None:
            continue
        h, w = img.shape[:2]
        gts = load_gt(label_dir / f"{path.stem}.txt", names, w, h)
        r = model.predict(img, conf=args.conf, verbose=False, device=args.device)[0]
        preds = [(r.names[int(c)], float(s), tuple(map(float, b)))
                 for b, s, c in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy(), r.boxes.cls.cpu().numpy())
                 if r.names[int(c)] in gradable]
        errors = match(gts, preds)
        for e in errors:
            totals[(e.kind, e.gt or e.pred)] += 1
            all_rows.append([path.name, e.kind, e.gt, e.pred, "" if e.conf is None else f"{e.conf:.3f}",
                             *(f"{v:.0f}" for v in e.box)])
        if audit_dir and n_audit < args.audit_max:
            n_audit = save_crops(img, path, errors, args.audit, audit_dir, n_audit)
        score = sum(1 for e in errors if (e.gt or e.pred) in args.focus and keep_for_ranking(e, args.min_side))
        if score:
            per_image.append((score, path, gts, errors))

    per_image.sort(key=lambda t: -t[0])
    for rank, (score, path, gts, errors) in enumerate(per_image[: args.top], 1):
        cv2.imwrite(str(out / f"{rank:02d}_{path.stem}.jpg"), annotate(cv2.imread(str(path)), gts, errors))
    with open(out / "errors.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["image", "kind", "gt", "pred", "conf", "x1", "y1", "x2", "y2"])
        wr.writerows(all_rows)

    lines = ["| Loại lỗi | Lớp | Số lượng |", "|---|---|---|"]
    lines += [f"| {k} | `{c}` | {n} |" for (k, c), n in sorted(totals.items(), key=lambda t: -t[1])]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nĐã lưu {min(args.top, len(per_image))} ảnh lỗi (đã làm mờ đầu) vào {out}")
    if audit_dir:
        print(f"Đã lưu {n_audit} crop kiểm tra nhãn lớp `{args.audit}` vào {audit_dir}")


if __name__ == "__main__":
    main()
