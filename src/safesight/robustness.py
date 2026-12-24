"""Độ bền với điều kiện ảnh xấu (A6, docs/ROADMAP.md mục 4.1).

Bộ test biến đổi: áp từng điều kiện lên SH17-test ở 3 mức độ, **seed cố định theo (ảnh, điều kiện, mức)**,
biến đổi trong RAM (không ghi ra đĩa). Mỗi bộ ảnh chỉ chạy mô hình MỘT lần, lưu cùng lúc:
  - dự đoán đã ghép nhãn cho mAP50 (`metrics.Predictions`)
  - bản ghi theo đầu cho sensitivity / specificity "thiếu mũ" (`thresholds` – cùng giao thức A5)

So sánh với ảnh gốc bằng **hiệu ghép cặp**: cùng ảnh, cùng nhãn, cùng mẫu bootstrap → CI của mức suy giảm.

Điều kiện (mức 1 / 2 / 3):
  low_light    thiếu sáng: gamma 1,8 / 2,5 / 3,5 và độ sáng × 0,8 / 0,6 / 0,45
  noise        nhiễu cảm biến: Gauss σ 10 / 20 / 35 (mức 3 thêm 1% nhiễu muối tiêu)
  motion_blur  mờ chuyển động: vệt 7 / 15 / 25 px, hướng ngẫu nhiên theo seed
  low_res_jpeg camera độ phân giải thấp + nén: cạnh dài 480 / 320 / 240 px rồi phóng lại, JPEG chất lượng 30 / 15 / 8
  (Đổi thiết bị / miền camera: so Construction-PPE val với SH17-test – lấy từ docs/benchmark.md.)

    python -m src.safesight.robustness --detector models/v0.2-s.pt --head models/head-check.pt --device 0 \
        --out runs/eval/a6-robustness
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

CONDITIONS = ("low_light", "noise", "motion_blur", "low_res_jpeg")
# "fog" KHÔNG có trong tăng cường huấn luyện v0.3 (data/make_aug.py) → kiểm tra tổng quát hóa sang biến đổi chưa thấy
EXTRA_CONDITIONS = ("fog",)
CONDITION_TEXT = {"low_light": "Thiếu sáng", "noise": "Nhiễu cảm biến", "motion_blur": "Mờ chuyển động",
                  "low_res_jpeg": "Độ phân giải thấp + nén JPEG", "fog": "Sương mù / bụi (chưa thấy khi huấn luyện)"}
SEVERITIES = (1, 2, 3)
OPERATING = {"mode": "override", "t_det": None, "t_head": 0.30}   # cấu hình mặc định sau A5
DETECTOR_ONLY = {"mode": "detector", "t_det": 0.25, "t_head": None}


def seed_for(name: str, condition: str, severity: int) -> int:
    return int(hashlib.md5(f"{name}|{condition}|{severity}".encode()).hexdigest()[:8], 16)


def corrupt(img: np.ndarray, condition: str, severity: int, seed: int = 0) -> np.ndarray:
    """Ảnh BGR uint8 sau biến đổi (ảnh mới, cùng kích thước)."""
    if severity == 0:
        return img.copy()
    s = severity - 1
    rng = np.random.default_rng(seed)
    if condition == "low_light":
        gamma, gain = (1.8, 2.5, 3.5)[s], (0.8, 0.6, 0.45)[s]
        x = (img.astype(np.float32) / 255.0) ** gamma * gain
        return np.clip(x * 255, 0, 255).astype(np.uint8)
    if condition == "noise":
        x = img.astype(np.float32) + rng.normal(0, (10, 20, 35)[s], img.shape)
        out = np.clip(x, 0, 255).astype(np.uint8)
        if severity == 3:
            m = rng.random(img.shape[:2])
            out[m < 0.005], out[m > 0.995] = 0, 255
        return out
    if condition == "motion_blur":
        k = (7, 15, 25)[s]
        kernel = np.zeros((k, k), np.float32)
        kernel[k // 2, :] = 1.0
        rot = cv2.getRotationMatrix2D((k / 2 - 0.5, k / 2 - 0.5), float(rng.uniform(0, 180)), 1.0)
        kernel = cv2.warpAffine(kernel, rot, (k, k))
        return cv2.filter2D(img, -1, kernel / max(kernel.sum(), 1e-6))
    if condition == "low_res_jpeg":
        h, w = img.shape[:2]
        side = (480, 320, 240)[s]
        f = min(1.0, side / max(h, w))
        small = cv2.resize(img, (max(1, round(w * f)), max(1, round(h * f))), interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, (30, 15, 8)[s]])
        return cv2.resize(cv2.imdecode(buf, cv2.IMREAD_COLOR), (w, h), interpolation=cv2.INTER_LINEAR)
    if condition == "fog":
        # Sương mù / bụi xưởng: trộn với màu xám sáng, đậm dần từ dưới lên trên ảnh, giảm tương phản
        h = img.shape[0]
        alpha = (0.35, 0.55, 0.72)[s] * np.linspace(1.0, 0.6, h, dtype=np.float32)[:, None, None]
        haze = np.full_like(img, 200, dtype=np.float32)
        return np.clip(img.astype(np.float32) * (1 - alpha) + haze * alpha, 0, 255).astype(np.uint8)
    raise ValueError(f"Điều kiện phải là một trong {CONDITIONS + EXTRA_CONDITIONS}, nhận: {condition}")


def collect(images: list[Path], detector: str, head: str, condition: str | None, severity: int, device=None,
            imgsz: int = 640, head_floor: float = 0.05, min_side: float = 12):
    """Một lượt chạy mô hình trên bộ ảnh đã biến đổi → (Predictions cho mAP, bản ghi theo đầu)."""
    from ultralytics import YOLO

    from .data.convert_sh17 import covered_fraction
    from .data.dataset_stats import parse_label_file
    from .eval_head import COVER, HEAD_IDS, _xywh
    from .head_check import HeadClassifier, square_crop
    from .metrics import Predictions, match_image

    det = YOLO(detector, task="detect")
    clf = HeadClassifier(head, device=None if Path(head).is_dir() else device)
    names, to_data = None, {}
    imgs, clss, confs, tps, gt_counts = [], [], [], [], []
    rows = {k: [] for k in ("img", "no_helmet", "det_helmet", "det_no_helmet", "p_pt", "head_px")}
    for i, path in enumerate(images):
        img = cv2.imread(str(path))
        if img is None:
            raise RuntimeError(f"Không đọc được {path}")
        if condition:
            img = corrupt(img, condition, severity, seed_for(path.name, condition, severity))
        h, w = img.shape[:2]
        label = path.parent.parent.parent / "labels" / path.parent.name / f"{path.stem}.txt"
        lab = parse_label_file(label, 12)[0] if label.exists() else []
        r = det.predict(img, conf=0.001, imgsz=imgsz, device=device, verbose=False, max_det=300)[0]
        if names is None:
            names = [r.names[k] for k in sorted(r.names)]
            to_data = {k: k for k in r.names}
        g_cls = np.array([c for c, *_ in lab], dtype=int)
        g_box = np.array([[(x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h]
                          for _, x, y, bw, bh in lab]).reshape(-1, 4)
        p_cls = r.boxes.cls.cpu().numpy().astype(int)
        p_conf = r.boxes.conf.cpu().numpy()
        p_box = r.boxes.xyxy.cpu().numpy()
        gt_counts.append(np.bincount(g_cls, minlength=len(names)))
        imgs.append(np.full(len(p_cls), i))
        clss.append(p_cls)
        confs.append(p_conf)
        tps.append(match_image(g_cls, g_box, p_cls, p_conf, p_box))
        # Bản ghi theo đầu (giao thức eval_head / thresholds)
        heads_gt = [(HEAD_IDS[c], tuple(b)) for c, b in zip(g_cls, g_box)
                    if c in HEAD_IDS and min(b[2] - b[0], b[3] - b[1]) >= min_side]
        if not heads_gt:
            continue
        probs = clf.prob_helmet([square_crop(img, b, 0.3, clf.imgsz) for _, b in heads_gt])
        sel = p_conf >= head_floor
        preds = [(names[k], float(s), tuple(map(float, b))) for k, s, b in zip(p_cls[sel], p_conf[sel], p_box[sel])]
        for (g, box), prob in zip(heads_gt, probs):
            best = {"helmet": 0.0, "no_helmet": 0.0}
            for name, conf, pbox in preds:
                if name in best and covered_fraction(_xywh(box), _xywh(pbox)) >= COVER:
                    best[name] = max(best[name], conf)
            rows["img"].append(i)
            rows["no_helmet"].append(g == "no_helmet")
            rows["det_helmet"].append(best["helmet"])
            rows["det_no_helmet"].append(best["no_helmet"])
            rows["p_pt"].append(prob)
            rows["head_px"].append(min(box[2] - box[0], box[3] - box[1]))
    cat = lambda xs, dt: np.concatenate(xs).astype(dt) if xs else np.zeros(0, dt)
    preds = Predictions(cat(imgs, int), cat(clss, int), cat(confs, float), cat(tps, bool), np.array(gt_counts), names)
    return preds, {k: np.asarray(v) for k, v in rows.items()}


def paired_ratio_diff(a: np.ndarray, b: np.ndarray, num: int, den: tuple[int, int], n_boot: int = 1000,
                      seed: int = 0) -> tuple[float, float, float]:
    """Hiệu tỷ lệ (b − a) với CI bootstrap ghép cặp theo ảnh. a, b: [TP, FN, TN, FP] theo ảnh, cùng thứ tự ảnh.
    num / den chỉ cột: sensitivity = (0, (0, 1)); specificity = (2, (2, 3))."""
    from .stats import ratio

    def stat(m, idx):
        s = m[idx].sum(0)
        return ratio(s[num], s[den[0]] + s[den[1]])

    rng = np.random.default_rng(seed)
    full = np.arange(len(a))
    point = stat(b, full) - stat(a, full)
    diffs = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(a), len(a))
        diffs.append(stat(b, idx) - stat(a, idx))
    return float(point), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def align_counts(rec_a: dict, rec_b: dict, cfg: dict) -> tuple[np.ndarray, np.ndarray]:
    """Đếm [TP, FN, TN, FP] theo ảnh của hai bộ, chỉ trên các ảnh có đầu ở cả hai (cùng nhãn nên luôn trùng)."""
    from .thresholds import per_image_counts, says_helmet

    def counts(rec):
        h = says_helmet(rec, cfg["mode"], cfg.get("t_det") or 0.0, cfg.get("t_head") or 0.0)
        return dict(zip(np.unique(rec["img"]), per_image_counts(rec, h)))

    ca, cb = counts(rec_a), counts(rec_b)
    keys = sorted(set(ca) & set(cb))
    return np.array([ca[k] for k in keys]), np.array([cb[k] for k in keys])


def person_recall(p, conf: float = 0.25, n_boot: int = 1000) -> tuple[float, float, float]:
    """Tỷ lệ người có nhãn được detector tìm thấy (hộp Person ≥ `conf`, IoU ≥ 0,5), CI bootstrap theo ảnh.

    Chỉ số cấp HỆ THỐNG: người không được tìm thấy thì không có cảnh báo nào – giao thức theo đầu (định vị theo nhãn)
    không thấy được kiểu lỗi này.
    """
    from .stats import bootstrap_ci, ratio

    pc = p.names.index("Person")
    sel = (p.cls == pc) & (p.conf >= conf)
    tp = np.bincount(p.img[sel], weights=p.tp[sel].astype(float), minlength=p.n_images)
    per = np.stack([tp, p.gt_counts[:, pc]], axis=1)
    per = per[per[:, 1] > 0]
    return bootstrap_ci(per, lambda s: ratio(s[0], s[1]), n_boot=n_boot)


def analyse(sets: dict, n_boot: int = 1000) -> list[dict]:
    """sets: {(điều kiện, mức): (Predictions, heads)}; khóa ("clean", 0) là ảnh gốc."""
    from .metrics import bootstrap_map, paired_difference
    from .thresholds import evaluate

    clean_p, clean_h = sets[("clean", 0)]
    clean_map = bootstrap_map(clean_p, n_boot)["mAP50"][0]
    out = []
    for (cond, sev), (p, rec) in sets.items():
        m = bootstrap_map(p, n_boot)
        row = {"condition": cond, "severity": sev, "mAP50": m["mAP50"],
               "no_helmet_AP50": m["per_class"].get("no_helmet"),
               "drop_pct": 100 * (clean_map - m["mAP50"][0]) / clean_map if clean_map else 0.0,
               "person_recall": person_recall(p, n_boot=n_boot)}
        if cond != "clean":
            row["mAP50_delta"] = paired_difference(clean_p, p, n_boot)
        for tag, cfg in (("op", OPERATING), ("det", DETECTOR_ONLY)):
            r = evaluate(rec, cfg)
            row[f"{tag}_sens"], row[f"{tag}_spec"] = r["sensitivity"], r["specificity"]
            row[f"{tag}_fn"], row[f"{tag}_fp"] = r["FN"], r["FP"]
            if cond != "clean":
                a, b = align_counts(clean_h, rec, cfg)
                row[f"{tag}_sens_delta"] = paired_ratio_diff(a, b, 0, (0, 1), n_boot)
                row[f"{tag}_spec_delta"] = paired_ratio_diff(a, b, 2, (2, 3), n_boot)
        out.append(row)
    return out


def to_markdown(rows: list[dict]) -> str:
    f3 = lambda t: f"{t[0]:.3f} [{t[1]:.3f}; {t[2]:.3f}]"
    fd = lambda t: f"{t[0]:+.3f} [{t[1]:+.3f}; {t[2]:+.3f}]"
    lines = ["| Điều kiện | Mức | mAP50 [CI] | Δ mAP50 ghép cặp [CI] | Suy giảm | **Tìm thấy người** [CI] | "
             "Sensitivity thiếu mũ* [CI] | Δ sens [CI] | Specificity* [CI] | Δ spec [CI] | Bỏ sót* | Báo nhầm* |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        name = "Ảnh gốc" if r["condition"] == "clean" else CONDITION_TEXT[r["condition"]]
        lines.append(f"| {name} | {r['severity'] or '–'} | {f3(r['mAP50'])} | "
                     f"{fd((r['mAP50_delta']['delta'], *r['mAP50_delta']['ci'])) if 'mAP50_delta' in r else '–'} | "
                     f"{r['drop_pct']:.1f}% | {f3(r['person_recall'])} | {f3(r['op_sens'])} | {fd(r['op_sens_delta']) if 'op_sens_delta' in r else '–'} | "
                     f"{f3(r['op_spec'])} | {fd(r['op_spec_delta']) if 'op_spec_delta' in r else '–'} | {r['op_fn']} | {r['op_fp']} |")
    lines += ["", "\\* Theo từng đầu, vị trí đầu lấy từ nhãn (giả định đã tìm thấy người) – đo riêng khâu phân loại có / không mũ. "
              "Tìm thấy người = hộp Person ≥ 0,25 khớp nhãn (IoU ≥ 0,5) – người không được tìm thấy thì không có cảnh báo nào."]
    return "\n".join(lines) + "\n"


def plot_curves(rows: list[dict], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    clean = next(r for r in rows if r["condition"] == "clean")
    fig, axes = plt.subplots(1, 4, figsize=(17, 4.2))
    panels = (("mAP50", "mAP50 (SH17-test)"), ("person_recall", "Tìm thấy người (hộp Person ≥ 0,25)"),
              ("op_sens", "Sensitivity thiếu mũ (vị trí đầu từ nhãn)"),
              ("op_spec", "Specificity (vị trí đầu từ nhãn)"))
    colors = {"low_light": "#2471a3", "noise": "#c0392b", "motion_blur": "#7d3c98", "low_res_jpeg": "#1e8449",
              "fog": "#7f8c8d"}
    for ax, (key, title) in zip(axes, panels):
        for cond in CONDITIONS + EXTRA_CONDITIONS:
            pts = sorted([(r["severity"], r[key]) for r in rows if r["condition"] == cond])
            if not pts:
                continue
            xs = [0] + [s for s, _ in pts]
            ys = [clean[key][0]] + [v[0] for _, v in pts]
            lo = [clean[key][1]] + [v[1] for _, v in pts]
            hi = [clean[key][2]] + [v[2] for _, v in pts]
            ax.plot(xs, ys, marker="o", color=colors[cond], label=CONDITION_TEXT[cond])
            ax.fill_between(xs, lo, hi, color=colors[cond], alpha=0.12)
        if key == "mAP50":
            ax.axhline(clean[key][0] * 0.85, color="#888", ls="--", lw=1, label="Ngưỡng KPI (−15%)")
        ax.set_xticks([0, 1, 2, 3], ["gốc", "nhẹ", "vừa", "nặng"])
        ax.set_title(title, fontsize=10)
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def pick_example(images: list[Path], lo: float = 40, hi: float = 160) -> Path:
    """Ảnh có nhiều đầu cỡ vừa nhất (dễ nhìn thấy tác động của từng điều kiện); hòa → tên file nhỏ nhất."""
    from .data.dataset_stats import parse_label_file
    from .eval_head import HEAD_IDS

    def score(p: Path) -> int:
        label = p.parent.parent.parent / "labels" / p.parent.name / f"{p.stem}.txt"
        if not label.exists():
            return 0
        img = cv2.imread(str(p))
        if img is None:
            return 0
        h, w = img.shape[:2]
        return sum(lo <= min(bw * w, bh * h) <= hi for c, _, _, bw, bh in parse_label_file(label, 12)[0] if c in HEAD_IDS)

    return max(images, key=lambda p: (score(p), -images.index(p)))


def example_grid(image: Path, path: Path, severity: int = 2) -> None:
    """Một ảnh SH17-test dưới mỗi điều kiện (mức `severity`), đầu người đã làm mờ trước khi lưu."""
    from .data.dataset_stats import parse_label_file
    from .eval_head import HEAD_IDS
    from .draw import _put_texts
    from .privacy import head_box, pixelate_regions

    img = cv2.imread(str(image))
    h, w = img.shape[:2]
    label = image.parent.parent.parent / "labels" / image.parent.name / f"{image.stem}.txt"
    # Làm mờ theo nhãn đầu VÀ 30% trên của hộp người (người không có nhãn đầu vẫn được che mặt)
    boxes = [(c, ((x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h))
             for c, x, y, bw, bh in parse_label_file(label, 12)[0]]
    heads = [b for c, b in boxes if c in HEAD_IDS] + [head_box(b) for c, b in boxes if c == 5]
    tiles = [("Ảnh gốc", img)] + [(CONDITION_TEXT[c], corrupt(img, c, severity, seed_for(image.name, c, severity)))
                                  for c in CONDITIONS]
    th = 300
    row = []
    for text, t in tiles:
        t = pixelate_regions(t, heads, pad=0.4)
        t = cv2.resize(t, (round(t.shape[1] * th / t.shape[0]), th))
        row.append(_put_texts(t, [(text, (8, 6), 18, (255, 255, 255))]))
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), np.hstack(row))


def paired_recall_diff(a, b, conf: float = 0.25, n_boot: int = 1000, seed: int = 0) -> tuple[float, float, float]:
    """Δ tìm thấy người (b − a) giữa hai mô hình trên CÙNG bộ ảnh, CI bootstrap ghép cặp theo ảnh."""
    def per_image(p):
        pc = p.names.index("Person")
        sel = (p.cls == pc) & (p.conf >= conf)
        return np.bincount(p.img[sel], weights=p.tp[sel].astype(float), minlength=p.n_images), p.gt_counts[:, pc]

    ta, ga = per_image(a)
    tb, gb = per_image(b)
    if not np.array_equal(ga, gb):
        raise ValueError("Hai bộ dự đoán không cùng ảnh / nhãn")
    keep = ga > 0
    ta, tb, g = ta[keep], tb[keep], ga[keep]
    rng = np.random.default_rng(seed)
    point = tb.sum() / g.sum() - ta.sum() / g.sum()
    diffs = []
    for _ in range(n_boot):
        i = rng.integers(0, len(g), len(g))
        diffs.append(tb[i].sum() / g[i].sum() - ta[i].sum() / g[i].sum())
    return float(point), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def compare(base_dir: Path, new_dir: Path, n_boot: int = 1000) -> str:
    """Bảng Δ (mô hình mới − mô hình cũ) theo điều kiện: mAP50 và tìm thấy người, CI ghép cặp theo ảnh."""
    from .metrics import Predictions, paired_difference

    fd = lambda t: f"{t[0]:+.3f} [{t[1]:+.3f}; {t[2]:+.3f}]"
    lines = [f"So sánh ghép cặp `{new_dir.name}` − `{base_dir.name}` (cùng ảnh, cùng biến đổi)", "",
             "| Điều kiện | Mức | mAP50 cũ → mới | **Δ mAP50** [CI] | Tìm thấy người cũ → mới | **Δ tìm thấy người** [CI] |",
             "|---|---|---|---|---|---|"]
    for cond, sev in [("clean", 0)] + [(c, s) for c in CONDITIONS + EXTRA_CONDITIONS for s in SEVERITIES]:
        fa, fb = base_dir / f"{cond}-{sev}-preds.npz", new_dir / f"{cond}-{sev}-preds.npz"
        if not (fa.exists() and fb.exists()):
            continue
        a, b = Predictions.load(fa), Predictions.load(fb)
        dm = paired_difference(a, b, n_boot)
        dr = paired_recall_diff(a, b, n_boot=n_boot)
        ra, rb = person_recall(a, n_boot=1)[0], person_recall(b, n_boot=1)[0]
        from .metrics import ap50_per_class

        ma = float(np.nanmean(ap50_per_class(a)))
        lines.append(f"| {'Ảnh gốc' if cond == 'clean' else CONDITION_TEXT[cond]} | {sev or '–'} | "
                     f"{ma:.3f} → {ma + dm['delta']:.3f} | {fd((dm['delta'], *dm['ci']))} | {ra:.3f} → {rb:.3f} | {fd(dr)} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Bảng suy giảm theo điều kiện ảnh xấu (A6)")
    ap.add_argument("--detector", default="models/v0.2-s.pt")
    ap.add_argument("--head", default="models/head-check.pt")
    ap.add_argument("--images", default="data/raw/sh17-cppe/images/test")
    ap.add_argument("--conditions", nargs="*", default=list(CONDITIONS), choices=CONDITIONS + EXTRA_CONDITIONS,
                    help="Bỏ trống (`--conditions`) = chỉ ảnh gốc")
    ap.add_argument("--device", default=None)
    ap.add_argument("--n-boot", type=int, default=1000)
    ap.add_argument("--limit", type=int, default=None, help="Chỉ dùng N ảnh đầu (chạy thử)")
    ap.add_argument("--out", default="runs/eval/a6-robustness")
    ap.add_argument("--figures", default=None,
                    help="Thư mục lưu hình (mặc định: --out). Báo cáo A6 dùng docs/experiments/img")
    ap.add_argument("--mlflow", action="store_true")
    ap.add_argument("--experiment", default="safesight-a6")
    ap.add_argument("--compare", default=None, help="Thư mục kết quả của mô hình cũ → bảng Δ ghép cặp (không chạy mô hình)")
    args = ap.parse_args(argv)
    if args.compare:
        md = compare(Path(args.compare), Path(args.out), args.n_boot)
        (Path(args.out) / "compare.md").write_text(md, encoding="utf-8")
        print(md)
        return

    from .data.dataset_stats import list_images
    from .metrics import Predictions

    out = Path(args.out)
    figs = Path(args.figures) if args.figures else out  # không ghi đè hình của báo cáo khi đo mô hình khác
    out.mkdir(parents=True, exist_ok=True)
    images = sorted(list_images(Path(args.images)))[: args.limit]
    sets = {}
    for cond, sev in [("clean", 0)] + [(c, s) for c in args.conditions for s in SEVERITIES]:
        pf, hf = out / f"{cond}-{sev}-preds.npz", out / f"{cond}-{sev}-heads.npz"
        if pf.exists() and hf.exists():
            sets[(cond, sev)] = (Predictions.load(pf), dict(np.load(hf)))
            continue
        print(f"{cond} mức {sev}: chạy {len(images)} ảnh ...", flush=True)
        p, rec = collect(images, args.detector, args.head, None if cond == "clean" else cond, sev, args.device)
        p.save(pf)
        np.savez_compressed(hf, **rec)
        sets[(cond, sev)] = (p, rec)

    rows = analyse(sets, args.n_boot)
    md = to_markdown(rows)
    (out / "robustness.md").write_text(md, encoding="utf-8")
    (out / "robustness.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    plot_curves(rows, figs / "a6-degradation.png")
    example_grid(pick_example(images[:300]), figs / "a6-conditions.jpg")
    print("\n" + md + f"\nHình: {figs / 'a6-degradation.png'}, {figs / 'a6-conditions.jpg'}")

    if args.mlflow:
        from .tracking import log_run

        for r in rows:
            metrics = {"mAP50": r["mAP50"][0], "drop_pct": r["drop_pct"], "sensitivity": r["op_sens"][0],
                       "specificity": r["op_spec"][0]}
            log_run(args.experiment, f"rob-{r['condition']}-{r['severity']}",
                    {"detector": args.detector, "head": args.head, "condition": r["condition"], "severity": r["severity"],
                     "operating_point": "override t_head 0.30"}, metrics, [out / "robustness.md"])


if __name__ == "__main__":
    main()
