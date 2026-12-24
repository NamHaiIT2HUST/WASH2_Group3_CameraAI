"""mAP50 theo lớp kèm khoảng tin cậy 95% bootstrap theo ảnh – cho mọi định dạng mô hình (.pt / .onnx / OpenVINO).

Cách làm (nhanh và tái lập):
  1. Chạy mô hình MỘT lần trên tập đánh giá, ghép dự đoán với nhãn ở IoU 0,5 trong từng ảnh
     (tham lam theo độ tin cậy giảm dần, mỗi nhãn ghép một lần – như Ultralytics) → lưu `predictions.npz`.
  2. Vì việc ghép chỉ phụ thuộc từng ảnh, một mẫu bootstrap chỉ là một bộ TRỌNG SỐ ảnh (số lần ảnh được bốc):
     AP tính lại bằng tổng có trọng số, không cần chạy lại mô hình. 1.000 mẫu mất vài giây.
  3. AP theo kiểu COCO 101 điểm recall, giống `ultralytics.utils.metrics.compute_ap`.

    python -m src.safesight.metrics --weights models/v0.2-s.pt models/v0.2-n.pt \
        --data configs/data/sh17-cppe.yaml configs/data/construction-ppe.yaml --device 0 --out runs/eval/a5-accuracy
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

IOU = 0.5
RECALL_POINTS = np.linspace(0, 1, 101)


def box_iou(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """IoU giữa hai tập hộp xyxy: (M, 4) × (N, 4) → (M, N)."""
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    lt = np.maximum(a[:, None, :2], b[None, :, :2])
    rb = np.minimum(a[:, None, 2:], b[None, :, 2:])
    inter = np.clip(rb - lt, 0, None).prod(-1)
    area = lambda x: (x[:, 2] - x[:, 0]) * (x[:, 3] - x[:, 1])
    return inter / (area(a)[:, None] + area(b)[None, :] - inter + 1e-9)


def match_image(gt_cls: np.ndarray, gt_box: np.ndarray, pred_cls: np.ndarray, pred_conf: np.ndarray,
                pred_box: np.ndarray, iou_thr: float = IOU) -> np.ndarray:
    """Cờ đúng/sai cho từng dự đoán (theo thứ tự đầu vào)."""
    tp = np.zeros(len(pred_cls), dtype=bool)
    if len(gt_cls) == 0 or len(pred_cls) == 0:
        return tp
    iou = box_iou(gt_box, pred_box) * (gt_cls[:, None] == pred_cls[None, :])
    matched = np.zeros(len(gt_cls), dtype=bool)
    for j in np.argsort(-pred_conf, kind="stable"):
        avail = np.where(matched, 0.0, iou[:, j])
        k = int(avail.argmax())
        if avail[k] >= iou_thr:
            tp[j], matched[k] = True, True
    return tp


def average_precision(tp: np.ndarray, n_gt: float, fp: np.ndarray | None = None) -> float:
    """AP kiểu COCO 101 điểm. `tp` (và `fp`) đã xếp theo độ tin cậy giảm dần; có thể là trọng số (bootstrap).
    Không truyền `fp` thì coi `tp` là cờ đúng/sai và fp = 1 − tp."""
    if n_gt <= 0:
        return float("nan")
    tp = np.asarray(tp, dtype=float)
    fp = 1 - tp if fp is None else np.asarray(fp, dtype=float)
    tpc, fpc = np.cumsum(tp), np.cumsum(fp)
    recall = tpc / (n_gt + 1e-16)
    precision = tpc / np.maximum(tpc + fpc, 1e-16)
    mpre = np.concatenate(([1.0], precision, [0.0], [0.0]))
    np.maximum.accumulate(mpre[::-1], out=mpre[::-1])  # đường bao precision
    return float(mpre[1 + np.searchsorted(recall, RECALL_POINTS)].mean())


@dataclass
class Predictions:
    """Dự đoán đã ghép của cả tập: mỗi dòng một hộp dự đoán; nhãn đếm theo (ảnh, lớp)."""

    img: np.ndarray       # (D,) chỉ số ảnh của mỗi dự đoán
    cls: np.ndarray       # (D,)
    conf: np.ndarray      # (D,)
    tp: np.ndarray        # (D,) bool
    gt_counts: np.ndarray  # (n_ảnh, n_lớp) số nhãn mỗi lớp trong mỗi ảnh
    names: list[str]

    @property
    def n_images(self) -> int:
        return self.gt_counts.shape[0]

    def save(self, path: str | Path) -> None:
        np.savez_compressed(path, img=self.img, cls=self.cls, conf=self.conf, tp=self.tp, gt_counts=self.gt_counts,
                            names=np.array(self.names))

    @classmethod
    def load(cls, path: str | Path) -> "Predictions":
        z = np.load(path)
        return cls(z["img"], z["cls"], z["conf"], z["tp"], z["gt_counts"], [str(n) for n in z["names"]])


def ap50_per_class(p: Predictions, weights: np.ndarray | None = None) -> np.ndarray:
    """AP50 cho từng lớp (NaN nếu lớp không có nhãn). `weights`: trọng số từng ảnh (bootstrap)."""
    w_img = np.ones(p.n_images) if weights is None else weights
    out = np.full(len(p.names), np.nan)
    n_gt = (p.gt_counts * w_img[:, None]).sum(0)
    for c in range(len(p.names)):
        if n_gt[c] <= 0:
            continue
        sel = np.flatnonzero(p.cls == c)
        sel = sel[np.argsort(-p.conf[sel], kind="stable")]
        w = w_img[p.img[sel]]
        keep = w > 0
        t, ww = p.tp[sel][keep], w[keep]
        out[c] = average_precision(ww * t, n_gt[c], fp=ww * ~t)
    return out


def bootstrap_map(p: Predictions, n_boot: int = 1000, alpha: float = 0.05, seed: int = 0) -> dict:
    """mAP50 và AP50 từng lớp, mỗi giá trị kèm CI 95% bootstrap theo ảnh (percentile)."""
    rng = np.random.default_rng(seed)
    point = ap50_per_class(p)
    present = ~np.isnan(point)
    boots = np.empty((n_boot, len(p.names)))
    for b in range(n_boot):
        counts = np.bincount(rng.integers(0, p.n_images, p.n_images), minlength=p.n_images).astype(float)
        boots[b] = ap50_per_class(p, counts)
    lo, hi = 100 * alpha / 2, 100 * (1 - alpha / 2)
    mean_boot = np.nanmean(boots[:, present], axis=1)
    per_class = {p.names[c]: (float(point[c]), float(np.nanpercentile(boots[:, c], lo)),
                              float(np.nanpercentile(boots[:, c], hi))) for c in np.flatnonzero(present)}
    return {"mAP50": (float(np.nanmean(point[present])), float(np.percentile(mean_boot, lo)),
                      float(np.percentile(mean_boot, hi))),
            "per_class": per_class, "n_images": p.n_images, "n_boot": n_boot}


def paired_difference(a: Predictions, b: Predictions, n_boot: int = 1000, alpha: float = 0.05, seed: int = 0) -> dict:
    """mAP50(b) − mAP50(a) với CI 95% bootstrap GHÉP CẶP: cả hai mô hình dùng chung từng mẫu ảnh lấy lại.

    Hai bộ dự đoán phải trên cùng tập ảnh theo cùng thứ tự (cùng `collect` trên cùng data.yaml).
    CI của hiệu số hẹp hơn nhiều so với so hai CI riêng lẻ, vì biến thiên do "ảnh khó / ảnh dễ" bị triệt tiêu.
    """
    if a.n_images != b.n_images or not np.array_equal(a.gt_counts, b.gt_counts):
        raise ValueError("Hai bộ dự đoán không cùng tập ảnh / nhãn")
    rng = np.random.default_rng(seed)
    present = ~np.isnan(ap50_per_class(a))
    point = float(np.nanmean(ap50_per_class(b)[present]) - np.nanmean(ap50_per_class(a)[present]))
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        w = np.bincount(rng.integers(0, a.n_images, a.n_images), minlength=a.n_images).astype(float)
        diffs[i] = np.nanmean(ap50_per_class(b, w)[present]) - np.nanmean(ap50_per_class(a, w)[present])
    lo, hi = np.percentile(diffs, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {"delta": point, "ci": (float(lo), float(hi)), "n_boot": n_boot}


def collect(weights: str, data_yaml: str, device=None, imgsz: int = 640, conf: float = 0.001) -> Predictions:
    """Chạy mô hình trên split test (nếu có) hoặc val của `data_yaml`, ghép với nhãn."""
    import cv2
    from ultralytics import YOLO
    from ultralytics.data.utils import check_det_dataset

    from .data.dataset_stats import list_images, parse_label_file

    data = check_det_dataset(data_yaml)
    names = [data["names"][i] for i in sorted(data["names"])]
    split = "test" if data.get("test") else "val"
    sources = data[split] if isinstance(data[split], list) else [data[split]]
    paths = []  # thư mục ảnh, hoặc file .txt liệt kê ảnh (ví dụ val SH17 tách theo nhiếp ảnh gia)
    for src in map(Path, sources):
        if src.suffix == ".txt":
            paths += [Path(line) if Path(line).is_absolute() else src.parent / line
                      for line in src.read_text(encoding="utf-8").split()]
        else:
            paths += list_images(src)
    model = YOLO(weights, task="detect")
    to_data = {}  # chỉ số lớp của mô hình → chỉ số lớp của tập dữ liệu (ghép theo tên)
    imgs, clss, confs, tps, gt_counts = [], [], [], [], []
    for path in paths:
        img = cv2.imread(str(path))
        if img is None:
            continue
        h, w = img.shape[:2]
        label = path.parent.parent.parent / "labels" / path.parent.name / f"{path.stem}.txt"
        rows = parse_label_file(label, len(names))[0] if label.exists() else []
        g_cls = np.array([r[0] for r in rows], dtype=int)
        g_box = np.array([[(x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h]
                          for _, x, y, bw, bh in rows]).reshape(-1, 4)
        r = model.predict(img, conf=conf, imgsz=imgsz, device=device, verbose=False, max_det=300)[0]
        if not to_data:
            to_data = {k: names.index(v) for k, v in r.names.items() if v in names}
        b = r.boxes
        k = b.cls.cpu().numpy().astype(int)
        keep = np.array([c in to_data for c in k], dtype=bool)
        p_cls = np.array([to_data[c] for c in k[keep]], dtype=int)
        p_conf = b.conf.cpu().numpy()[keep]
        p_box = b.xyxy.cpu().numpy()[keep]
        idx = len(gt_counts)
        gt_counts.append(np.bincount(g_cls, minlength=len(names)))
        imgs.append(np.full(len(p_cls), idx))
        clss.append(p_cls)
        confs.append(p_conf)
        tps.append(match_image(g_cls, g_box, p_cls, p_conf, p_box))
    cat = lambda xs, dt: np.concatenate(xs).astype(dt) if xs else np.zeros(0, dt)
    return Predictions(cat(imgs, int), cat(clss, int), cat(confs, float), cat(tps, bool), np.array(gt_counts), names)


def to_markdown(results: list[dict]) -> str:
    lines = []
    for data in dict.fromkeys(r["data"] for r in results):
        rs = [r for r in results if r["data"] == data]
        classes = list(dict.fromkeys(c for r in rs for c in r["per_class"]))
        lines += [f"### {Path(data).stem} ({rs[0]['n_images']} ảnh, CI 95% bootstrap {rs[0]['n_boot']} lần theo ảnh)", "",
                  "| Lớp | " + " | ".join(r["model"] for r in rs) + " |", "|---" * (len(rs) + 1) + "|"]
        fmt = lambda t: f"{t[0]:.3f} [{t[1]:.3f}; {t[2]:.3f}]"
        for c in classes:
            lines.append(f"| `{c}` | " + " | ".join(fmt(r["per_class"][c]) if c in r["per_class"] else "–" for r in rs) + " |")
        lines.append("| **mAP50** | " + " | ".join(f"**{fmt(r['mAP50'])}**" for r in rs) + " |")
        lines.append("")
    return "\n".join(lines)


def model_label(weights: str) -> str:
    p = Path(weights)
    return p.name.removesuffix("_openvino_model") + (" (OpenVINO)" if p.is_dir() else "")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="mAP50 theo lớp kèm CI 95% bootstrap theo ảnh")
    ap.add_argument("--weights", nargs="+", required=True, help=".pt, .onnx hoặc thư mục *_openvino_model")
    ap.add_argument("--data", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default=None)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--n-boot", type=int, default=1000)
    ap.add_argument("--mlflow", action="store_true")
    ap.add_argument("--experiment", default="safesight-a5")
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    results = []
    old = out / "accuracy.json"  # gộp với các lần chạy trước (ví dụ .pt trên GPU, .onnx / OpenVINO trên CPU)
    previous = json.loads(old.read_text(encoding="utf-8")) if old.exists() else []
    for data in args.data:
        for w in args.weights:
            cache = out / f"{model_label(w).replace(' ', '_')}-{Path(data).stem}.npz"
            if cache.exists():
                print(f"Dùng lại dự đoán đã lưu: {cache}")
                p = Predictions.load(cache)
            else:
                print(f"Chạy {w} trên {data} ...")
                p = collect(w, data, args.device, args.imgsz)
                p.save(cache)
            r = {"model": model_label(w), "weights": w, "data": data, **bootstrap_map(p, args.n_boot)}
            results.append(r)
            print(f"  mAP50 = {r['mAP50'][0]:.3f} [{r['mAP50'][1]:.3f}; {r['mAP50'][2]:.3f}]")
    done = {(r["weights"], r["data"]) for r in results}
    merged = [r for r in previous if (r["weights"], r["data"]) not in done] + results
    (out / "accuracy.json").write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    md = to_markdown(merged)
    (out / "accuracy.md").write_text(md, encoding="utf-8")
    print("\n" + md)
    if args.mlflow:
        from .tracking import log_run

        for r in results:
            metrics = {"mAP50": r["mAP50"][0], "mAP50_ci_low": r["mAP50"][1], "mAP50_ci_high": r["mAP50"][2]}
            metrics.update({f"{c.lower()}_AP50": v[0] for c, v in r["per_class"].items()})
            log_run(args.experiment, f"acc-{r['model']}-{Path(r['data']).stem}",
                    {"weights": r["weights"], "data": r["data"], "imgsz": args.imgsz, "n_boot": r["n_boot"],
                     "protocol": "AP50 per class, bootstrap by image"}, metrics, [out / "accuracy.md"])


if __name__ == "__main__":
    main()
