"""So sánh detector và head-check trên từng cái đầu có nhãn (helmet / no_helmet) của một tập test.

Giao thức (định vị theo nhãn – "oracle localization"): mỗi đầu trong nhãn là một mẫu.
  - Detector: "có mũ" nếu một hộp dự đoán `helmet` che ≥ 30% đầu và tin cậy hơn mọi hộp `no_helmet` che đầu đó.
  - Head-check: bộ phân loại chạy trên ảnh cắt vuông quanh đầu (cùng cách cắt khi chạy thật).
Lớp dương = KHÔNG đội mũ (vi phạm): sensitivity = vi phạm được phát hiện; specificity = người đội mũ không bị báo nhầm.
  - Kết hợp (luật định trước, chưa chọn theo test): "cả hai đồng ý mới coi là đội mũ" (ưu tiên an toàn) và
    "một bên nói có mũ là đủ" (ưu tiên ít báo nhầm).
Khoảng tin cậy 95% bằng bootstrap theo ảnh. Có thể ghi hai run (detector / head-check) vào MLflow.

    python -m src.safesight.eval_head --data configs/data/sh17-cppe.yaml --detector models/v0.1-s.pt \
        --head models/head-check.pt --device 0 --out runs/eval/head-check --mlflow
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from .data.convert_sh17 import covered_fraction
from .data.dataset_stats import list_images, parse_label_file
from .head_check import square_crop
from .stats import bootstrap_ci, fmt_ci, ratio

HEAD_IDS = {0: "helmet", 6: "no_helmet"}  # không gian lớp Construction-PPE
COVER = 0.3


def _xywh(box):
    x1, y1, x2, y2 = box
    return ((x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1)


def detector_says_helmet(gt_box, preds) -> bool:
    """preds: [(tên, conf, (x1, y1, x2, y2))]."""
    best = {"helmet": 0.0, "no_helmet": 0.0}
    g = _xywh(gt_box)
    for name, conf, box in preds:
        if name in best and covered_fraction(g, _xywh(box)) >= COVER:
            best[name] = max(best[name], conf)
    return best["helmet"] > 0 and best["helmet"] >= best["no_helmet"]


def counts_for(gt_classes: list[str], says_helmet: list[bool]) -> np.ndarray:
    """[TP, FN, TN, FP] với lớp dương = no_helmet."""
    c = np.zeros(4)
    for g, h in zip(gt_classes, says_helmet):
        if g == "no_helmet":
            c[0 if not h else 1] += 1
        else:
            c[2 if h else 3] += 1
    return c


def summarize(per_image: np.ndarray, seed: int = 0) -> dict:
    sens = bootstrap_ci(per_image, lambda s: ratio(s[0], s[0] + s[1]), seed=seed)
    spec = bootstrap_ci(per_image, lambda s: ratio(s[2], s[2] + s[3]), seed=seed)
    tot = per_image.sum(axis=0)
    return {"sensitivity": sens, "specificity": spec, "TP": int(tot[0]), "FN": int(tot[1]),
            "TN": int(tot[2]), "FP": int(tot[3])}


def threshold_sweep(gt: list[list[str]], probs: list[list[float]], thresholds) -> list[dict]:
    rows = []
    for t in thresholds:
        per = np.array([counts_for(g, [p >= t for p in ps]) for g, ps in zip(gt, probs)])
        tot = per.sum(axis=0)
        rows.append({"threshold": t, "sensitivity": ratio(tot[0], tot[0] + tot[1]),
                     "specificity": ratio(tot[2], tot[2] + tot[3])})
    return rows


def to_markdown(results: dict, sweep: list[dict], meta: dict) -> str:
    lines = [f"Tập: `{meta['data']}` (split `{meta['split']}`) · {meta['heads']} đầu trong {meta['images']} ảnh · "
             f"bỏ đầu < {meta['min_side']} px · lớp dương = **không đội mũ**", "",
             "| Hệ thống | Sensitivity (phát hiện không mũ) [CI 95%] | Specificity (không báo nhầm người đội mũ) [CI 95%] | TP | FN | TN | FP |",
             "|---|---|---|---|---|---|---|"]
    for name, r in results.items():
        lines.append(f"| {name} | {fmt_ci(*r['sensitivity'])} | {fmt_ci(*r['specificity'])} | "
                     f"{r['TP']} | {r['FN']} | {r['TN']} | {r['FP']} |")
    lines += ["", "Quét ngưỡng head-check (xác suất có mũ ≥ ngưỡng ⇒ coi là đội mũ):", "",
              "| Ngưỡng | Sensitivity | Specificity |", "|---|---|---|"]
    lines += [f"| {r['threshold']:.2f} | {r['sensitivity']:.3f} | {r['specificity']:.3f} |" for r in sweep]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Đánh giá head-check so với detector trên từng đầu có nhãn")
    ap.add_argument("--data", required=True)
    ap.add_argument("--detector", required=True)
    ap.add_argument("--head", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--conf", type=float, default=0.35)
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--min-side", type=float, default=12)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--device", default=None)
    ap.add_argument("--mlflow", action="store_true", help="Ghi 2 run (detector / head-check) vào MLflow")
    ap.add_argument("--experiment", default="safesight-a4")
    args = ap.parse_args(argv)

    from ultralytics import YOLO
    from ultralytics.data.utils import check_det_dataset

    from .head_check import HeadClassifier

    data = check_det_dataset(args.data)
    split = "test" if data.get("test") else "val"
    img_dir = Path(data[split])
    lbl_dir = img_dir.parent.parent / "labels" / img_dir.name
    detector = YOLO(args.detector)
    clf = HeadClassifier(args.head, device=args.device)

    det_counts, head_counts, and_counts, or_counts, all_gt, all_probs, n_heads = [], [], [], [], [], [], 0
    for path in list_images(img_dir):
        label = lbl_dir / f"{path.stem}.txt"
        img = cv2.imread(str(path))
        if img is None or not label.exists():
            continue
        h, w = img.shape[:2]
        heads = []
        for c, xc, yc, bw, bh in parse_label_file(label, len(data["names"]))[0]:
            box = ((xc - bw / 2) * w, (yc - bh / 2) * h, (xc + bw / 2) * w, (yc + bh / 2) * h)
            if c in HEAD_IDS and min(box[2] - box[0], box[3] - box[1]) >= args.min_side:
                heads.append((HEAD_IDS[c], box))
        if not heads:
            continue
        r = detector.predict(img, conf=args.conf, imgsz=args.imgsz, verbose=False, device=args.device)[0]
        preds = [(r.names[int(k)], float(s), tuple(map(float, b)))
                 for b, s, k in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy(), r.boxes.cls.cpu().numpy())]
        gt = [g for g, _ in heads]
        probs = clf.prob_helmet([square_crop(img, b, 0.3, clf.imgsz) for _, b in heads])
        det = [detector_says_helmet(b, preds) for _, b in heads]
        head = [p >= args.threshold for p in probs]
        det_counts.append(counts_for(gt, det))
        head_counts.append(counts_for(gt, head))
        and_counts.append(counts_for(gt, [d and h for d, h in zip(det, head)]))
        or_counts.append(counts_for(gt, [d or h for d, h in zip(det, head)]))
        all_gt.append(gt)
        all_probs.append(probs)
        n_heads += len(heads)

    det_name, head_name = f"Detector ({Path(args.detector).stem})", f"Head-check (ngưỡng {args.threshold})"
    results = {det_name: summarize(np.array(det_counts)), head_name: summarize(np.array(head_counts)),
               "Kết hợp – cả hai đồng ý mới là có mũ": summarize(np.array(and_counts)),
               "Kết hợp – một bên nói có mũ là đủ": summarize(np.array(or_counts))}
    sweep = threshold_sweep(all_gt, all_probs, [0.3, 0.4, 0.5, 0.6, 0.7, 0.8])
    meta = {"data": args.data, "split": split, "heads": n_heads, "images": len(det_counts), "min_side": args.min_side}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    md = to_markdown(results, sweep, meta)
    (out / "head_check.md").write_text(md, encoding="utf-8")
    (out / "head_check.json").write_text(json.dumps({"meta": meta, "results": results, "sweep": sweep},
                                                    ensure_ascii=False, indent=2), encoding="utf-8")
    print(md)

    if args.mlflow:
        from .tracking import log_run

        base = {"data": args.data, "split": split, "detector": args.detector, "conf": args.conf,
                "imgsz": args.imgsz, "min_side": args.min_side, "protocol": "per-head oracle localization"}
        for name, extra in ((det_name, {"system": "detector"}),
                            (head_name, {"system": "detector+head-check", "head_weights": args.head,
                                         "threshold": args.threshold}),
                            ("Kết hợp – cả hai đồng ý mới là có mũ", {"system": "fusion-and", "head_weights": args.head,
                                                                     "threshold": args.threshold})):
            r = results[name]
            metrics = {"sensitivity": r["sensitivity"][0], "sensitivity_ci_low": r["sensitivity"][1],
                       "sensitivity_ci_high": r["sensitivity"][2], "specificity": r["specificity"][0],
                       "specificity_ci_low": r["specificity"][1], "specificity_ci_high": r["specificity"][2]}
            log_run(args.experiment, f"{extra['system']}-{Path(args.detector).stem}", {**base, **extra}, metrics,
                    [out / "head_check.md", out / "head_check.json"])
        print(f"Đã ghi 3 run vào MLflow (experiment `{args.experiment}`)")


if __name__ == "__main__":
    main()
