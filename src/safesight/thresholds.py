"""Chọn ngưỡng cảnh báo "thiếu mũ bảo hộ" có biện luận (A5, docs/ROADMAP.md mục 3.4).

Đơn vị đánh giá: từng ĐẦU có nhãn (giao thức của `eval_head.py`); lớp dương = KHÔNG đội mũ (vi phạm).

Ba tham số được chọn cùng lúc:
  - `t_det`  : ngưỡng tin cậy của detector (hộp `helmet` / `no_helmet` dưới ngưỡng bị bỏ)
  - `t_head` : ngưỡng xác suất có mũ của head-check
  - `mode`   : `detector` (chỉ detector) · `override` (chỉ head-check) · `and` · `or` (xem head_check.fuse)

Tiêu chí (định trước, trước khi nhìn test): **tối đa specificity với điều kiện sensitivity ≥ 0,95 trên val**.
Lý do: bỏ sót một người không đội mũ có thể dẫn tới chấn thương đầu; một lần báo nhầm chỉ tốn vài giây của cán bộ
an toàn (và bị lọc thêm bởi bộ lọc theo đợt + nút bác bỏ trên dashboard). Ngân sách "≤ 2 báo động giả / giờ" chưa
đo được vì chưa có video dài có nhãn → đo ở Phase 4.

Tập val phải SẠCH với cả hai mô hình:
  - Construction-PPE val: detector v0.2 không học (chỉ dùng chọn epoch), head-check không học.
  - Ảnh SH17 nằm trong val theo nhiếp ảnh gia của v0.2 (`train_val.txt`) VÀ trong val của head-check.
Báo cáo cuối trên SH17-test, kèm CI 95% bootstrap theo ảnh.

    python -m src.safesight.thresholds --detector models/v0.2-s.pt --head models/head-check.pt \
        --head-int8 models/head-check_int8_openvino_model --device 0 --out runs/eval/a5-thresholds
"""

from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path

import numpy as np

from .eval_head import COVER, HEAD_IDS, _xywh, summarize
from .stats import fmt_ci, ratio

MODES = ("detector", "override", "and", "or")
T_DET = tuple(round(x, 2) for x in np.arange(0.25, 0.61, 0.05))
T_HEAD = tuple(round(x, 2) for x in np.arange(0.30, 0.81, 0.05))


def val_images(cppe: Path, sh17: Path, head_crops: Path) -> list[Path]:
    """Ảnh val sạch với cả detector v0.2 và head-check (xem docstring mô-đun)."""
    from .data.dataset_stats import list_images

    sh17_val = {Path(line).stem for line in (sh17 / "train_val.txt").read_text(encoding="utf-8").split()}
    head_val = {p.stem.rsplit("_", 1)[0] for p in (head_crops / "val").rglob("*.jpg")}
    imgs = list(list_images(cppe / "images" / "val"))
    imgs += [p for p in list_images(sh17 / "images" / "train") if p.stem in sh17_val & head_val]
    return sorted(imgs)


def collect(images: list[Path], detector: str, heads: dict[str, str], device=None, conf_floor: float = 0.05,
            min_side: float = 12, imgsz: int = 640) -> dict[str, np.ndarray]:
    """Một dòng mỗi đầu có nhãn: ảnh, nhãn, độ tin cậy helmet / no_helmet cao nhất của detector, xác suất có mũ
    của từng bộ phân loại trong `heads` ({tên: trọng số})."""
    import cv2
    from ultralytics import YOLO

    from .data.convert_sh17 import covered_fraction
    from .data.dataset_stats import parse_label_file
    from .head_check import HeadClassifier, square_crop

    det = YOLO(detector)
    clfs = {name: HeadClassifier(w, device=None if Path(w).is_dir() else device) for name, w in heads.items()}
    rows = {k: [] for k in ("img", "no_helmet", "det_helmet", "det_no_helmet", *[f"p_{n}" for n in heads])}
    for i, path in enumerate(images):
        label = path.parent.parent.parent / "labels" / path.parent.name / f"{path.stem}.txt"
        img = cv2.imread(str(path))
        if img is None or not label.exists():
            continue
        h, w = img.shape[:2]
        heads_gt = []
        for c, xc, yc, bw, bh in parse_label_file(label, 12)[0]:
            box = ((xc - bw / 2) * w, (yc - bh / 2) * h, (xc + bw / 2) * w, (yc + bh / 2) * h)
            if c in HEAD_IDS and min(box[2] - box[0], box[3] - box[1]) >= min_side:
                heads_gt.append((HEAD_IDS[c], box))
        if not heads_gt:
            continue
        r = det.predict(img, conf=conf_floor, imgsz=imgsz, device=device, verbose=False)[0]
        preds = [(r.names[int(k)], float(s), tuple(map(float, b)))
                 for b, s, k in zip(r.boxes.xyxy.cpu().numpy(), r.boxes.conf.cpu().numpy(), r.boxes.cls.cpu().numpy())]
        probs = {n: c.prob_helmet([square_crop(img, b, 0.3, c.imgsz) for _, b in heads_gt]) for n, c in clfs.items()}
        for j, (g, box) in enumerate(heads_gt):
            best = {"helmet": 0.0, "no_helmet": 0.0}
            for name, conf, pbox in preds:
                if name in best and covered_fraction(_xywh(box), _xywh(pbox)) >= COVER:
                    best[name] = max(best[name], conf)
            rows["img"].append(i)
            rows["no_helmet"].append(g == "no_helmet")
            rows["det_helmet"].append(best["helmet"])
            rows["det_no_helmet"].append(best["no_helmet"])
            for n in heads:
                rows[f"p_{n}"].append(probs[n][j])
    return {k: np.asarray(v) for k, v in rows.items()}


def says_helmet(rec: dict, mode: str, t_det: float, t_head: float, head: str = "pt") -> np.ndarray:
    """Kết luận "đội mũ" cho từng đầu theo cấu hình (cùng quy tắc với eval_head / head_check.fuse)."""
    hc = np.where(rec["det_helmet"] >= t_det, rec["det_helmet"], 0.0)
    nh = np.where(rec["det_no_helmet"] >= t_det, rec["det_no_helmet"], 0.0)
    det = (hc > 0) & (hc >= nh)
    clf = rec[f"p_{head}"] >= t_head
    return {"detector": det, "override": clf, "and": det & clf, "or": det | clf}[mode]


def per_image_counts(rec: dict, helmet: np.ndarray) -> np.ndarray:
    """[TP, FN, TN, FP] theo ảnh (lớp dương = không đội mũ) – đầu vào cho bootstrap theo ảnh."""
    pos = rec["no_helmet"].astype(bool)
    cols = np.stack([pos & ~helmet, pos & helmet, ~pos & helmet, ~pos & ~helmet], axis=1).astype(float)
    imgs = np.unique(rec["img"])
    return np.array([cols[rec["img"] == i].sum(0) for i in imgs])


def sweep(rec: dict, head: str = "pt") -> list[dict]:
    rows = []
    for mode in MODES:
        t_dets = T_DET if mode != "override" else (None,)
        t_heads = T_HEAD if mode != "detector" else (None,)
        for t_det, t_head in itertools.product(t_dets, t_heads):
            h = says_helmet(rec, mode, t_det or 0.0, t_head or 0.0, head)
            c = per_image_counts(rec, h).sum(0)
            rows.append({"mode": mode, "t_det": t_det, "t_head": t_head,
                         "sensitivity": ratio(c[0], c[0] + c[1]), "specificity": ratio(c[2], c[2] + c[3])})
    return rows


def add_sens_lower_bound(rows: list[dict], rec: dict, n_boot: int = 300, head: str = "pt") -> list[dict]:
    """Thêm `sens_lo` = cận dưới CI 95% bootstrap theo ảnh của sensitivity cho mỗi cấu hình (dùng chung mẫu ảnh)."""
    rng = np.random.default_rng(0)
    imgs = np.unique(rec["img"])
    draws = [rng.integers(0, len(imgs), len(imgs)) for _ in range(n_boot)]
    for r in rows:
        per = per_image_counts(rec, says_helmet(rec, r["mode"], r["t_det"] or 0.0, r["t_head"] or 0.0, head))
        vals = [ratio(per[d, 0].sum(), per[d, 0].sum() + per[d, 1].sum()) for d in draws]
        r["sens_lo"] = float(np.percentile(vals, 2.5))
    return rows


def choose(rows: list[dict], target_sens: float = 0.95, criterion: str = "point") -> dict:
    """Tối đa specificity với sensitivity ≥ target; hòa → sensitivity cao hơn → cấu hình đơn giản hơn.

    criterion="point": điều kiện trên giá trị điểm (tiêu chí A5). criterion="ci": trên CẬN DƯỚI CI 95% (`sens_lo`,
    từ `add_sens_lower_bound`) – bài học A5: cấu hình được chọn đạt đúng 0,950, không còn biên an toàn.
    """
    simple = {m: i for i, m in enumerate(MODES)}
    key = "sens_lo" if criterion == "ci" else "sensitivity"
    ok = [r for r in rows if r[key] >= target_sens]
    if not ok:  # không cấu hình nào đạt → lấy sensitivity cao nhất
        return max(rows, key=lambda r: (r["sensitivity"], r["specificity"]))
    return max(ok, key=lambda r: (round(r["specificity"], 6), round(r["sensitivity"], 6), -simple[r["mode"]]))


def describe(cfg: dict) -> str:
    parts = [cfg["mode"]]
    if cfg.get("t_det") is not None:
        parts.append(f"t_det={cfg['t_det']:.2f}")
    if cfg.get("t_head") is not None:
        parts.append(f"t_head={cfg['t_head']:.2f}")
    return " · ".join(parts)


def evaluate(rec: dict, cfg: dict, head: str = "pt") -> dict:
    h = says_helmet(rec, cfg["mode"], cfg.get("t_det") or 0.0, cfg.get("t_head") or 0.0, head)
    return summarize(per_image_counts(rec, h))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Chọn ngưỡng cảnh báo thiếu mũ trên val, báo cáo trên test")
    ap.add_argument("--detector", required=True)
    ap.add_argument("--head", required=True)
    ap.add_argument("--head-int8", default=None, help="Head-check INT8 (OpenVINO) để so sánh và cho calibration")
    ap.add_argument("--cppe", default="data/raw/construction-ppe")
    ap.add_argument("--sh17", default="data/raw/sh17-cppe")
    ap.add_argument("--head-crops", default="data/raw/head-crops")
    ap.add_argument("--target-sens", type=float, default=0.95)
    ap.add_argument("--criterion", choices=("point", "ci"), default="point",
                    help="point: sensitivity ≥ mục tiêu (A5); ci: cận dưới CI 95% ≥ mục tiêu (an toàn hơn)")
    ap.add_argument("--device", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mlflow", action="store_true")
    ap.add_argument("--experiment", default="safesight-a5")
    args = ap.parse_args(argv)

    from .data.dataset_stats import list_images

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    heads = {"pt": args.head, **({"int8": args.head_int8} if args.head_int8 else {})}
    sets = {"val": val_images(Path(args.cppe), Path(args.sh17), Path(args.head_crops)),
            "test": sorted(list_images(Path(args.sh17) / "images" / "test"))}
    recs = {}
    for name, imgs in sets.items():
        cache = out / f"heads-{name}.npz"
        if cache.exists():
            recs[name] = dict(np.load(cache))
        else:
            print(f"Thu thập {name}: {len(imgs)} ảnh ...")
            recs[name] = collect(imgs, args.detector, heads, args.device)
            np.savez_compressed(cache, **recs[name])
        r = recs[name]
        print(f"  {name}: {len(r['img'])} đầu ({int(r['no_helmet'].sum())} không mũ) trong {len(np.unique(r['img']))} ảnh")

    rows = sweep(recs["val"])
    if args.criterion == "ci":
        rows = add_sens_lower_bound(rows, recs["val"])
    chosen = choose(rows, args.target_sens, args.criterion)
    baselines = {"Mặc định A4 (and · t_det 0.35 · t_head 0.50)": {"mode": "and", "t_det": 0.35, "t_head": 0.5},
                 "Chỉ detector, ngưỡng 0.35": {"mode": "detector", "t_det": 0.35, "t_head": None}}
    best_det = choose([r for r in rows if r["mode"] == "detector"], args.target_sens)
    configs = {f"**Đã chọn trên val: {describe(chosen)}**": chosen, **baselines,
               f"Chỉ detector, chọn trên val ({describe(best_det)})": best_det}

    lines = [f"Val: {len(np.unique(recs['val']['img']))} ảnh, {len(recs['val']['img'])} đầu · "
             f"Test (SH17): {len(np.unique(recs['test']['img']))} ảnh, {len(recs['test']['img'])} đầu · "
             f"tiêu chí: tối đa specificity với sensitivity ≥ {args.target_sens} trên val", "",
             "| Cấu hình | Val sens | Val spec | **Test sensitivity [CI 95%]** | **Test specificity [CI 95%]** | Bỏ sót | Báo nhầm |",
             "|---|---|---|---|---|---|---|"]
    report = {"chosen": chosen, "target_sens": args.target_sens, "configs": {}}
    for label, cfg in configs.items():
        v, t = evaluate(recs["val"], cfg), evaluate(recs["test"], cfg)
        report["configs"][label] = {"cfg": cfg, "val": v, "test": t}
        lines.append(f"| {label} | {v['sensitivity'][0]:.3f} | {v['specificity'][0]:.3f} | {fmt_ci(*t['sensitivity'])} | "
                     f"{fmt_ci(*t['specificity'])} | {t['FN']} | {t['FP']} |")
    if "int8" in heads and chosen["mode"] != "detector":
        t8 = evaluate(recs["test"], chosen, "int8")
        lines.append(f"| Cấu hình đã chọn, head-check **INT8** | – | – | {fmt_ci(*t8['sensitivity'])} | "
                     f"{fmt_ci(*t8['specificity'])} | {t8['FN']} | {t8['FP']} |")
        report["int8_test"] = t8

    # Mặt Pareto trên val (để thảo luận đánh đổi)
    lines += ["", "Mặt Pareto trên val (không cấu hình nào tốt hơn ở cả hai chỉ số):", "",
              "| Cấu hình | Sensitivity | Specificity |", "|---|---|---|"]
    pareto = [r for r in rows if not any(o["sensitivity"] >= r["sensitivity"] and o["specificity"] >= r["specificity"]
                                         and (o["sensitivity"], o["specificity"]) != (r["sensitivity"], r["specificity"])
                                         for o in rows)]
    seen = set()
    for r in sorted(pareto, key=lambda r: -r["sensitivity"]):
        key = (round(r["sensitivity"], 4), round(r["specificity"], 4))
        if key not in seen:
            seen.add(key)
            lines.append(f"| {describe(r)} | {r['sensitivity']:.3f} | {r['specificity']:.3f} |")
    md = "\n".join(lines) + "\n"
    (out / "thresholds.md").write_text(md, encoding="utf-8")
    (out / "thresholds.json").write_text(json.dumps({**report, "sweep": rows}, ensure_ascii=False, indent=2, default=str),
                                         encoding="utf-8")
    print("\n" + md)

    if args.mlflow:
        from .tracking import log_run

        t = report["configs"][next(iter(configs))]["test"]
        log_run(args.experiment, f"thr-{describe(chosen)}",
                {"detector": args.detector, "head": args.head, "criterion": f"max spec s.t. sens>={args.target_sens} on val",
                 **{k: v for k, v in chosen.items() if k in ("mode", "t_det", "t_head")}},
                {"test_sensitivity": t["sensitivity"][0], "test_sensitivity_ci_low": t["sensitivity"][1],
                 "test_specificity": t["specificity"][0], "test_specificity_ci_low": t["specificity"][1]},
                [out / "thresholds.md"])


if __name__ == "__main__":
    main()
