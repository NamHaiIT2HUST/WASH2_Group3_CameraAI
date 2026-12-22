"""Giám sát chất lượng khung hình: báo "chất lượng thấp – không đảm bảo phát hiện" thay vì im lặng thất bại.

Vì sao (A6, docs/robustness.md): khi ảnh xấu (độ phân giải thấp + nén, nhiễu nặng…), detector bỏ sót người hàng
loạt (tìm thấy người 0,88 → 0,003) mà giao diện không báo gì – không có người thì không có cảnh báo. Bộ giám sát này
đo vài đặc trưng rẻ của khung hình và bật cờ khi ảnh nằm ngoài vùng mô hình đã được kiểm chứng.

Đặc trưng (trên ảnh xám thu về cạnh dài `ANALYSIS_SIDE` px):
  brightness   độ sáng trung bình 0–255                     → quá tối nếu thấp
  sharpness    phương sai Laplacian                          → mờ / mất chi tiết nếu thấp
  upscale      phương sai Laplacian ở ½ kích thước / ở kích thước gốc
               (ảnh phóng to từ ảnh nhỏ gần như không mất gì khi thu nhỏ → tỷ số lớn) → độ phân giải thấp nếu cao
  noise        σ nhiễu ước lượng (Immerkær 1996) trên vùng giữa 512×512 ở ĐỘ PHÂN GIẢI GỐC (thu nhỏ làm mịn nhiễu,
               lần đo đầu trên ảnh thu nhỏ chỉ bắt được 2% khung nhiễu σ 20)  → nhiễu nếu cao
Ngưỡng chọn trên ảnh **val sạch** (SH17 val theo nhiếp ảnh gia) – mỗi đặc trưng một phía, sao cho tổng số khung tốt
bị cờ ≈ 5% – rồi kiểm chứng trên các bộ ảnh test đã biến đổi của `robustness.py`.

    python -m src.safesight.quality calibrate --out runs/eval/a6-quality   # chọn ngưỡng trên val, kiểm chứng trên test
"""

from __future__ import annotations

import argparse
import json
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

ANALYSIS_SIDE = 640
# Ngưỡng mặc định = kết quả `calibrate` trên 779 ảnh val sạch (cờ nhầm 4% trên test sạch; docs/robustness.md)
DEFAULT_THRESHOLDS = {"brightness_min": 32.9, "sharpness_min": 73.1, "upscale_max": 3.3, "noise_max": 9.2}
ISSUE_TEXT = {"brightness_min": "quá tối", "sharpness_min": "mờ / mất chi tiết", "upscale_max": "độ phân giải thấp",
              "noise_max": "nhiễu"}
_NOISE_KERNEL = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], np.float64)


def features(frame: np.ndarray) -> dict[str, float]:
    h, w = frame.shape[:2]
    f = min(1.0, ANALYSIS_SIDE / max(h, w))
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
    if f < 1.0:
        gray = cv2.resize(gray, (max(1, round(w * f)), max(1, round(h * f))), interpolation=cv2.INTER_AREA)
    g = gray.astype(np.float64)
    lap = cv2.Laplacian(g, cv2.CV_64F).var()
    half = cv2.resize(gray, (max(1, gray.shape[1] // 2), max(1, gray.shape[0] // 2)), interpolation=cv2.INTER_AREA)
    lap_half = cv2.Laplacian(half.astype(np.float64), cv2.CV_64F).var()
    full = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
    ch, cw = min(512, h), min(512, w)
    crop = full[(h - ch) // 2:(h - ch) // 2 + ch, (w - cw) // 2:(w - cw) // 2 + cw].astype(np.float64)
    noise = (np.sqrt(np.pi / 2) / (6 * max(1, (cw - 2) * (ch - 2)))
             * np.abs(cv2.filter2D(crop, -1, _NOISE_KERNEL)[1:-1, 1:-1]).sum())
    return {"brightness": float(g.mean()), "sharpness": float(lap), "upscale": float(lap_half / max(lap, 1e-6)),
            "noise": float(noise)}


def issues(feat: dict[str, float], thr: dict[str, float] = DEFAULT_THRESHOLDS) -> list[str]:
    """Danh sách khóa ngưỡng bị vi phạm (rỗng = khung hình đạt)."""
    out = []
    if feat["brightness"] < thr["brightness_min"]:
        out.append("brightness_min")
    if feat["sharpness"] < thr["sharpness_min"]:
        out.append("sharpness_min")
    if feat["upscale"] > thr["upscale_max"]:
        out.append("upscale_max")
    if feat["noise"] > thr["noise_max"]:
        out.append("noise_max")
    return out


@dataclass
class QualityMonitor:
    """Kiểm tra mỗi `every` khung; bật cờ khi ≥ `need` trong `window` lần kiểm tra gần nhất có vấn đề (tránh nhấp nháy)."""

    thresholds: dict = field(default_factory=lambda: dict(DEFAULT_THRESHOLDS))
    every: int = 15
    window: int = 4
    need: int = 3
    _hist: deque = field(default_factory=deque)
    _frame: int = 0
    _last: list = field(default_factory=list)
    active: bool = False

    def update(self, frame: np.ndarray) -> bool:
        """Trả về True khi trạng thái cờ vừa đổi (để ghi log)."""
        self._frame += 1
        if (self._frame - 1) % self.every:
            return False
        found = issues(features(frame), self.thresholds)
        self._hist.append(found)
        if len(self._hist) > self.window:
            self._hist.popleft()
        bad = sum(bool(x) for x in self._hist)
        was = self.active
        if not self.active and bad >= self.need:
            self.active = True
        elif self.active and bad == 0:
            self.active = False
        self._last = sorted({k for x in self._hist for k in x}) if self.active else []
        return self.active != was

    @property
    def message(self) -> str:
        if not self.active:
            return ""
        return "Chất lượng hình ảnh thấp (" + ", ".join(ISSUE_TEXT[k] for k in self._last) + ") – không đảm bảo phát hiện"


def choose_thresholds(clean: dict[str, np.ndarray], target_flag: float = 0.05) -> dict[str, float]:
    """Mỗi đặc trưng một ngưỡng một phía ở phân vị target/4 của ảnh sạch (tổng ≈ target khung tốt bị cờ)."""
    q = 100 * target_flag / 4
    return {"brightness_min": float(np.percentile(clean["brightness"], q)),
            "sharpness_min": float(np.percentile(clean["sharpness"], q)),
            "upscale_max": float(np.percentile(clean["upscale"], 100 - q)),
            "noise_max": float(np.percentile(clean["noise"], 100 - q))}


def cmd_calibrate(args) -> None:
    from .data.dataset_stats import list_images
    from .metrics import Predictions
    from .robustness import CONDITION_TEXT, CONDITIONS, SEVERITIES, corrupt, seed_for

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    def feats(paths, cond=None, sev=0):
        rows = []
        for p in paths:
            img = cv2.imread(str(p))
            if cond:
                img = corrupt(img, cond, sev, seed_for(p.name, cond, sev))
            rows.append(features(img))
        return {k: np.array([r[k] for r in rows]) for k in rows[0]}

    # 1. Chọn ngưỡng trên val sạch (ảnh SH17-train giữ lại theo nhiếp ảnh gia – không dùng test)
    sh17 = Path(args.sh17)
    val = [sh17 / line[2:] for line in (sh17 / "train_val.txt").read_text(encoding="utf-8").split()]
    thr = choose_thresholds(feats(val), args.target_flag)
    (out / "thresholds.json").write_text(json.dumps(thr, indent=2), encoding="utf-8")

    # 2. Kiểm chứng trên test: tỷ lệ khung bị cờ theo điều kiện, và tỷ lệ tìm thấy người ở khung bị cờ / không bị cờ
    test = sorted(list_images(Path(args.images)))[: args.limit]
    lines = [f"Ngưỡng (chọn trên {len(val)} ảnh val sạch, mục tiêu cờ nhầm ≈ {args.target_flag:.0%}): "
             + ", ".join(f"{k} = {v:.1f}" for k, v in thr.items()), "",
             "| Điều kiện | Mức | Khung bị cờ | Tìm thấy người – khung bị cờ | Tìm thấy người – khung không cờ |",
             "|---|---|---|---|---|"]
    report = {"thresholds": thr, "rows": []}
    for cond, sev in [("clean", 0)] + [(c, s) for c in CONDITIONS for s in SEVERITIES]:
        f = feats(test, None if cond == "clean" else cond, sev)
        flag = np.array([bool(issues({k: f[k][i] for k in f}, thr)) for i in range(len(test))])
        rec_flag = rec_ok = None
        pf = Path(args.robustness) / f"{cond}-{sev}-preds.npz"
        if pf.exists():
            p = Predictions.load(pf)
            pc = p.names.index("Person")
            sel = (p.cls == pc) & (p.conf >= 0.25)
            tp = np.bincount(p.img[sel], weights=p.tp[sel].astype(float), minlength=p.n_images)[: len(test)]
            gt = p.gt_counts[: len(test), pc]
            rec = lambda m: float(tp[m].sum() / gt[m].sum()) if gt[m].sum() else float("nan")
            rec_flag, rec_ok = rec(flag), rec(~flag)
        name = "Ảnh gốc" if cond == "clean" else CONDITION_TEXT[cond]
        lines.append(f"| {name} | {sev or '–'} | {flag.mean():.0%} | "
                     f"{'–' if rec_flag is None or np.isnan(rec_flag) else f'{rec_flag:.3f}'} | "
                     f"{'–' if rec_ok is None or np.isnan(rec_ok) else f'{rec_ok:.3f}'} |")
        report["rows"].append({"condition": cond, "severity": sev, "flag_rate": float(flag.mean()),
                               "recall_flagged": rec_flag, "recall_ok": rec_ok})
        print(lines[-1], flush=True)
    md = "\n".join(lines) + "\n"
    (out / "quality.md").write_text(md, encoding="utf-8")
    (out / "quality.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n" + md)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Giám sát chất lượng khung hình")
    ap.add_argument("command", choices=("calibrate",))
    ap.add_argument("--sh17", default="data/raw/sh17-cppe")
    ap.add_argument("--images", default="data/raw/sh17-cppe/images/test")
    ap.add_argument("--robustness", default="runs/eval/a6-robustness")
    ap.add_argument("--target-flag", type=float, default=0.05)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--out", default="runs/eval/a6-quality")
    args = ap.parse_args(argv)
    cmd_calibrate(args)


if __name__ == "__main__":
    main()
