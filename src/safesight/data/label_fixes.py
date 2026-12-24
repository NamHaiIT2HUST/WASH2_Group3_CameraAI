"""Sửa nhãn SH17-test đã xác minh bằng mắt (issue #52) và báo cáo lại chỉ số với CẢ nhãn cũ lẫn nhãn đã sửa.

Không sửa file dữ liệu gốc: danh sách sửa nằm trong `configs/data/sh17-test-label-fixes.csv` (tên ảnh + hộp đầu
theo pixel + nhãn cũ/mới + ghi chú; không có ảnh hay mặt người). Khi đánh giá, các đầu khớp (cùng ảnh, IoU ≥ 0,9)
được đổi nhãn trong bộ nhớ.

Cách lập danh sách (p5, docs/experiments/p5-v03.md mục 6): xem TOÀN BỘ đầu "không mũ" mà ít nhất một cấu hình nói
"có mũ" – v0.2 + head-check v1 0,30; v0.3 + head-check v2 0,70; chỉ detector v0.2 / v0.3 – tổng 69 đầu. Chỉ sửa ca
nhìn rõ vỏ mũ bảo hộ; ca không chắc giữ nguyên nhãn cũ (không sửa tập test theo hướng có lợi cho mô hình).

    python -m src.safesight.data.label_fixes --heads runs/eval/a6-robustness/clean-0-heads.npz \
        runs/eval/p5-v03-h2/clean-0-heads.npz --names "v0.2 + v1 (A5)" "v0.3 + v2 (v1.0)" --out runs/eval/p5-labelfix
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np

FIXES = Path("configs/data/sh17-test-label-fixes.csv")


def load_fixes(path: str | Path = FIXES) -> list[dict]:
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    for r in rows:
        r["box"] = tuple(float(r[k]) for k in ("x1", "y1", "x2", "y2"))
    return rows


def iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def match(heads: list[tuple[int, tuple, str]], names: list[str], fixes: list[dict], min_iou: float = 0.9) -> np.ndarray:
    """Chỉ số các đầu (theo thứ tự `subgroups.head_boxes`) cần đổi nhãn. Báo lỗi nếu một dòng sửa không khớp đầu nào."""
    by_image: dict[str, list[int]] = {}
    for k, (i, _, _) in enumerate(heads):
        by_image.setdefault(names[i], []).append(k)
    out = []
    for f in fixes:
        cands = [k for k in by_image.get(f["image"], []) if iou(heads[k][1], f["box"]) >= min_iou]
        if len(cands) != 1 or heads[cands[0]][2] != f["old"]:
            raise ValueError(f"Dòng sửa không khớp đúng một đầu nhãn '{f['old']}': {f['image']} {f['box']}")
        out.append(cands[0])
    return np.array(sorted(out), dtype=int)


def relabel(rec: dict, flip: np.ndarray) -> dict:
    """Bản sao của bản ghi đầu với nhãn đã sửa (no_helmet → helmet ở các chỉ số `flip`)."""
    new = dict(rec)
    new["no_helmet"] = rec["no_helmet"].copy()
    new["no_helmet"][flip] = False
    return new


def rates(rec: dict, cfg: dict, n_boot: int = 1000) -> dict:
    from ..stats import bootstrap_ci, ratio
    from ..thresholds import per_image_counts, says_helmet

    h = says_helmet(rec, cfg["mode"], cfg.get("t_det") or 0.0, cfg.get("t_head") or 0.0)
    c = np.array(per_image_counts(rec, h))  # [TP, FN, TN, FP] theo ảnh
    tp, fn, tn, fp = c.sum(axis=0)
    return {"sens": bootstrap_ci(c, lambda s: ratio(s[0], s[0] + s[1]), n_boot),
            "spec": bootstrap_ci(c, lambda s: ratio(s[2], s[2] + s[3]), n_boot),
            "fn": int(fn), "fp": int(fp), "pos": int(tp + fn), "neg": int(tn + fp)}


def to_markdown(rows: list[tuple[str, dict, dict]], n_fix: int) -> str:
    from ..stats import fmt_ci

    lines = [f"Nhãn đã sửa: {n_fix} đầu `no_helmet` → `helmet` (configs/data/sh17-test-label-fixes.csv)", "",
             "| Cấu hình | Nhãn | Đầu không mũ / có mũ | Sensitivity [CI] | Specificity [CI] | Bỏ sót | Báo nhầm |",
             "|---|---|---|---|---|---|---|"]
    for name, old, new in rows:
        for tag, r in (("gốc", old), ("**đã sửa**", new)):
            lines.append(f"| {name} | {tag} | {r['pos']} / {r['neg']} | {fmt_ci(*r['sens'])} | {fmt_ci(*r['spec'])} | "
                         f"{r['fn']} | {r['fp']} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    from ..robustness import OPERATING
    from ..subgroups import head_boxes
    from .dataset_stats import list_images

    ap = argparse.ArgumentParser(description="Báo cáo chỉ số thiếu mũ với nhãn SH17-test gốc và đã sửa (#52)")
    ap.add_argument("--heads", nargs="+", required=True, help="Bản ghi đầu SH17-test (*-heads.npz)")
    ap.add_argument("--names", nargs="+", required=True)
    ap.add_argument("--t-heads", nargs="+", type=float, default=None, help="Ngưỡng head-check (override) cho từng bộ")
    ap.add_argument("--images", default="data/raw/sh17-cppe/images/test")
    ap.add_argument("--fixes", default=str(FIXES))
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    images = sorted(list_images(Path(args.images)))
    heads = head_boxes(images)
    flip = match(heads, [p.name for p in images], load_fixes(args.fixes))
    t_heads = args.t_heads or [OPERATING["t_head"]] * len(args.heads)
    rows = []
    for path, name, t in zip(args.heads, args.names, t_heads):
        rec = dict(np.load(path))
        if len(rec["img"]) != len(heads):
            raise RuntimeError(f"{path}: số đầu không khớp với {args.images}")
        cfg = {**OPERATING, "t_head": t}
        rows.append((f"{name} · ngưỡng {t:.2f}", rates(rec, cfg), rates(relabel(rec, flip), cfg)))
    md = to_markdown(rows, len(flip))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "label-fixes.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
