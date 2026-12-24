"""Hiệu chỉnh độ tin cậy: ECE, reliability diagram, temperature scaling (A5, docs/ROADMAP.md mục 3.5).

Câu hỏi: khi hệ thống nói "tin cậy 0,8", có đúng khoảng 80% số lần như vậy là đúng không?

  - **Head-check** (quyết định cảnh báo mũ): xác suất có mũ của từng đầu (từ `thresholds.py`, file heads-*.npz).
    Độ tin cậy = xác suất của lớp được dự đoán; "đúng" = khớp nhãn.
  - **Detector**: độ tin cậy của từng hộp `person` / `helmet` / `no_helmet` có conf ≥ 0,25 (vùng vận hành);
    "đúng" = khớp một nhãn cùng lớp với IoU ≥ 0,5 (từ `metrics.py`, file *.npz).
  - ECE 10 bin đều, CI 95% bootstrap theo ảnh.
  - Temperature scaling: p' = sigmoid(logit(p) / T), T chọn trên **val** (tối thiểu NLL), đánh giá trên test.
    T > 1 ⇒ mô hình quá tự tin; T < 1 ⇒ thiếu tự tin.
  - Isotonic (PAV, issue #51): hàm đơn điệu không giảm fit trên val. Temperature chỉ có 1 tham số nên với detector
    (thiếu tự tin ở vùng cao nhưng gần đúng ở vùng thấp) nó kéo điểm thấp xuống quá mức: 0,35 → 0,18 trong khi tỷ lệ
    đúng ~0,5. Bảng hiển thị đang dùng nằm trong `configs/calibration.json` (`--write-config` để ghi lại).

    python -m src.safesight.calibration --heads runs/eval/a5-thresholds --preds runs/eval/a5-accuracy \
        --out runs/eval/a5-calibration --figures docs/experiments/img
    # v1.0: fit trên val chính thức (công trường + nhà máy), ghi bảng hiển thị
    python -m src.safesight.calibration --heads runs/eval/p5-thresholds --det-models v0.3-s.pt \
        --det-val construction-ppe sh17-val --out runs/eval/p5-calibration --figures runs/eval/p5-calibration --write-config
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

EPS = 1e-6
DET_CLASSES = ("Person", "helmet", "no_helmet")
# Nhiệt độ chọn trên val ở A5 (docs/benchmark.md mục 5): detector thiếu tự tin, head-check hơi quá tự tin.
# Chỉ dùng khi không có configs/calibration.json (bảng hiển thị v1.0).
DISPLAY_T = {"detector": 0.40, "head_check": 1.21}
CONFIG = Path(__file__).resolve().parents[2] / "configs" / "calibration.json"
_display: dict | None = None


def logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, EPS, 1 - EPS)
    return np.log(p / (1 - p))


def scale(p: np.ndarray, t: float) -> np.ndarray:
    return 1 / (1 + np.exp(-logit(p) / t))


def display_conf(conf: float, source: str = "detector") -> float:
    """Độ tin cậy ĐÃ HIỆU CHỈNH để hiển thị cho người dùng ("0,8" ≈ đúng 80% số lần).

    Chỉ dùng để hiển thị / ghi nhật ký; mọi ngưỡng nội bộ (lọc hộp, head-check) vẫn dùng điểm thô đã chọn ở A5.
    """
    global _display
    if _display is None:
        _display = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}
    cfg = _display.get(source)
    if cfg and cfg.get("method") == "isotonic":
        return float(np.interp(float(conf), cfg["x"], cfg["y"]))
    t = cfg["T"] if cfg else DISPLAY_T.get(source, 1.0)
    p = min(max(float(conf), EPS), 1 - EPS)
    return float(1 / (1 + np.exp(-np.log(p / (1 - p)) / t)))


def fit_isotonic(p: np.ndarray, y: np.ndarray, min_count: int = 50) -> tuple[np.ndarray, np.ndarray]:
    """Hồi quy isotonic (pool-adjacent-violators có trọng số) → các nút (x, y) đơn điệu không giảm để nội suy.

    Trước khi chạy PAV, mẫu đã sắp theo p được gom thành nhóm liên tiếp ≥ `min_count` mẫu: PAV thuần cho khối
    vài mẫu ở hai đầu (ví dụ 2 hộp sai ở conf 0,25 → hiển thị 0,00), tức là học thuộc nhiễu của val.
    Nút của mỗi khối đặt tại x trung bình (có trọng số) của khối.
    """
    order = np.argsort(p, kind="stable")
    ps, ts = p[order].astype(float), y[order].astype(float)
    n_groups = max(1, len(ps) // min_count)
    blocks: list[list[float]] = []  # [tổng y, tổng x, số mẫu]
    for gp, gt in zip(np.array_split(ps, n_groups), np.array_split(ts, n_groups)):
        blocks.append([gt.sum(), gp.sum(), float(len(gp))])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][2] >= blocks[-1][0] / blocks[-1][2]:
            b = blocks.pop()
            blocks[-1] = [blocks[-1][0] + b[0], blocks[-1][1] + b[1], blocks[-1][2] + b[2]]
    return np.array([b[1] / b[2] for b in blocks]), np.array([b[0] / b[2] for b in blocks])


def isotonic(p: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    return np.interp(p, xs, ys)


def fit_temperature(p: np.ndarray, y: np.ndarray, lo: float = 0.05, hi: float = 20.0, iters: int = 80) -> float:
    """T tối thiểu NLL nhị phân của p'=sigmoid(logit(p)/T) so với nhãn y ∈ {0,1}.

    Tìm kiếm tỷ lệ vàng trên log T (NLL lồi một đỉnh theo T) – chỉ cần NumPy.
    """
    z = logit(p)

    def nll(log_t):
        q = np.clip(1 / (1 + np.exp(-z / np.exp(log_t))), EPS, 1 - EPS)
        return -np.mean(y * np.log(q) + (1 - y) * np.log(1 - q))

    a, b = np.log(lo), np.log(hi)
    g = (np.sqrt(5) - 1) / 2
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = nll(c), nll(d)
    for _ in range(iters):
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = nll(c)
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = nll(d)
    return float(np.exp((a + b) / 2))


def ece(conf: np.ndarray, correct: np.ndarray, bins: int = 10, lo: float = 0.0) -> float:
    """Expected Calibration Error: trung bình có trọng số |độ chính xác − độ tin cậy| trên các bin đều trong [lo, 1]."""
    edges = np.linspace(lo, 1, bins + 1)
    idx = np.clip(np.digitize(conf, edges[1:-1]), 0, bins - 1)
    total = 0.0
    for b in range(bins):
        m = idx == b
        if m.any():
            total += m.mean() * abs(correct[m].mean() - conf[m].mean())
    return float(total)


def reliability(conf: np.ndarray, correct: np.ndarray, bins: int = 10, lo: float = 0.0) -> list[tuple]:
    """[(độ tin cậy TB, độ chính xác, số mẫu)] cho từng bin có dữ liệu."""
    edges = np.linspace(lo, 1, bins + 1)
    idx = np.clip(np.digitize(conf, edges[1:-1]), 0, bins - 1)
    return [(float(conf[idx == b].mean()), float(correct[idx == b].mean()), int((idx == b).sum()))
            for b in range(bins) if (idx == b).any()]


def ece_ci(conf, correct, img, bins=10, lo=0.0, n_boot=1000, seed=0) -> tuple[float, float, float]:
    """ECE kèm CI 95% bootstrap theo ảnh."""
    rng = np.random.default_rng(seed)
    imgs = np.unique(img)
    groups = {i: np.flatnonzero(img == i) for i in imgs}
    vals = []
    for _ in range(n_boot):
        sel = np.concatenate([groups[i] for i in rng.choice(imgs, len(imgs))])
        vals.append(ece(conf[sel], correct[sel], bins, lo))
    return ece(conf, correct, bins, lo), float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def head_arrays(rec: dict, key: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(xác suất có mũ, nhãn có mũ 0/1, ảnh)."""
    return rec[key].astype(float), (~rec["no_helmet"].astype(bool)).astype(float), rec["img"]


def binary_conf(p: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Độ tin cậy của lớp được dự đoán và cờ đúng."""
    pred = p >= 0.5
    return np.where(pred, p, 1 - p), (pred == (y > 0.5)).astype(float)


def det_arrays(pred_file: Path, conf_min: float = 0.25) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    from .metrics import Predictions

    p = Predictions.load(pred_file)
    cls_ok = np.isin(p.cls, [p.names.index(c) for c in DET_CLASSES if c in p.names])
    m = cls_ok & (p.conf >= conf_min)
    return p.conf[m], p.tp[m].astype(float), p.img[m]


def plot(panels: list[tuple[str, list[tuple[str, list[tuple]]]]], path: Path, lo: float = 0.0) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, len(panels), figsize=(4.6 * len(panels), 4.4), squeeze=False)
    colors = ["#c0392b", "#2471a3", "#7d3c98", "#1e8449"]
    for ax, (title, series) in zip(axes[0], panels):
        ax.plot([lo, 1], [lo, 1], color="#888", lw=1, ls="--", label="Hiệu chỉnh hoàn hảo")
        for (label, pts), c in zip(series, colors):
            x, y, n = zip(*pts)
            ax.plot(x, y, marker="o", color=c, lw=1.6, label=label)
            for xi, yi, ni in zip(x, y, n):
                ax.annotate(str(ni), (xi, yi), fontsize=6, color=c, xytext=(2, -8), textcoords="offset points")
        ax.set_xlim(lo, 1)
        ax.set_ylim(0, 1.02)
        ax.set_xlabel("Độ tin cậy dự đoán")
        ax.set_ylabel("Tỷ lệ đúng thực tế")
        ax.set_title(title, fontsize=10)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="ECE + reliability diagram + temperature scaling")
    ap.add_argument("--heads", default="runs/eval/a5-thresholds", help="Thư mục có heads-val.npz / heads-test.npz")
    ap.add_argument("--preds", default="runs/eval/a5-accuracy", help="Thư mục có dự đoán *.npz của metrics.py")
    ap.add_argument("--det-models", nargs="+", default=["v0.2-s.pt", "v0.2-s_int8_(OpenVINO)"])
    ap.add_argument("--det-val", nargs="+", default=["construction-ppe"],
                    help="Tập fit hiệu chỉnh detector (split val; nhiều tập thì gộp lại)")
    ap.add_argument("--det-test", default="sh17-cppe")
    ap.add_argument("--conf-min", type=float, default=0.25)
    ap.add_argument("--out", default="runs/eval/a5-calibration")
    ap.add_argument("--figures", default="docs/experiments/img")
    ap.add_argument("--write-config", action="store_true",
                    help="Ghi bảng hiển thị vào configs/calibration.json (detector: isotonic của mô hình đầu tiên; "
                         "head-check: T của bản PyTorch)")
    args = ap.parse_args(argv)

    out, figs = Path(args.out), Path(args.figures)
    out.mkdir(parents=True, exist_ok=True)
    rows, report = [], {}
    fmt = lambda t: f"{t[0]:.3f} [{t[1]:.3f}; {t[2]:.3f}]"

    # Head-check
    val = dict(np.load(Path(args.heads) / "heads-val.npz"))
    test = dict(np.load(Path(args.heads) / "heads-test.npz"))
    head_series, head_t = [], None
    for key, label in (("p_pt", "Head-check PyTorch"), ("p_int8", "Head-check INT8")):
        if key not in val:
            continue
        pv, yv, _ = head_arrays(val, key)
        pt_, yt, it = head_arrays(test, key)
        t = fit_temperature(pv, yv)
        head_t = t if key == "p_pt" else head_t
        c0, k0 = binary_conf(pt_, yt)
        c1, k1 = binary_conf(scale(pt_, t), yt)
        e0, e1 = ece_ci(c0, k0, it), ece_ci(c1, k1, it)
        rows.append((label, f"{t:.2f}", fmt(e0), fmt(e1), "–", len(pt_)))
        report[label] = {"T": t, "ece_before": e0, "ece_after": e1, "n": int(len(pt_))}
        head_series.append((label, [(f"{label} – gốc", reliability(c0, k0, lo=0.5)),
                                    (f"{label} – sau T={t:.2f}", reliability(c1, k1, lo=0.5))]))
    plot([(title, s) for title, s in head_series], figs / "a5-reliability-head.png", lo=0.5)

    # Detector
    det_panels, det_iso = [], None
    for m in args.det_models:
        fvs = [Path(args.preds) / f"{m}-{v}.npz" for v in args.det_val]
        ft = Path(args.preds) / f"{m}-{args.det_test}.npz"
        missing = [f.name for f in (*fvs, ft) if not f.exists()]
        if missing:
            print(f"Bỏ qua detector {m}: thiếu {', '.join(missing)}")
            continue
        fit = [det_arrays(f, args.conf_min) for f in fvs]
        cv, kv = np.concatenate([a[0] for a in fit]), np.concatenate([a[1] for a in fit])
        ct, kt, it = det_arrays(ft, args.conf_min)
        t = fit_temperature(cv, kv)
        xs, ys = fit_isotonic(cv, kv)
        st, si = scale(ct, t), isotonic(ct, xs, ys)
        e0, e1, e2 = (ece_ci(c, kt, it, lo=args.conf_min) for c in (ct, st, si))
        label = f"Detector {m.replace('_(OpenVINO)', ' OpenVINO')}"
        rows.append((label, f"{t:.2f}", fmt(e0), fmt(e1), fmt(e2), len(ct)))
        report[label] = {"T": t, "ece_before": e0, "ece_after": e1, "ece_isotonic": e2, "n": int(len(ct)),
                         "fit_on": args.det_val, "n_fit": int(len(cv))}
        det_iso = det_iso or (m, xs, ys)
        det_panels.append((label, [("gốc", reliability(ct, kt, lo=args.conf_min)),
                                   (f"sau T={t:.2f}", reliability(st, kt, lo=args.conf_min)),
                                   ("sau isotonic", reliability(si, kt, lo=args.conf_min))]))
    if det_panels:
        plot(det_panels, figs / "a5-reliability-detector.png", lo=args.conf_min)

    lines = ["| Mô hình | T (fit trên val) | ECE test – gốc [CI 95%] | ECE test – sau temperature [CI 95%] | "
             "ECE test – sau isotonic [CI 95%] | Số mẫu test |", "|---|---|---|---|---|---|"]
    lines += [f"| {a} | {b} | {c} | {d} | {e} | {f} |" for a, b, c, d, e, f in rows]
    md = "\n".join(lines) + "\n"
    (out / "calibration.md").write_text(md, encoding="utf-8")
    (out / "calibration.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.write_config:
        if det_iso is None or head_t is None:
            raise SystemExit("--write-config cần cả dự đoán detector và bản ghi head-check")
        m, xs, ys = det_iso
        cfg = {"detector": {"method": "isotonic", "model": m, "fit_on": args.det_val,
                            "x": [round(float(v), 4) for v in xs], "y": [round(float(v), 4) for v in ys]},
               "head_check": {"method": "temperature", "T": round(head_t, 3), "fit_on": str(args.heads)}}
        CONFIG.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Đã ghi {CONFIG}")
    print(md + f"\nHình: {figs / 'a5-reliability-head.png'}, {figs / 'a5-reliability-detector.png'}")


if __name__ == "__main__":
    main()
