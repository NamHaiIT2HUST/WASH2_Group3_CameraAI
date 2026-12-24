"""Phân tích nhóm con / thiên lệch của cảnh báo "thiếu mũ" (A6, docs/ROADMAP.md mục 4.2).

Câu hỏi: hệ thống có bảo vệ một số nhóm người KÉM hơn không? Đơn vị: từng đầu có nhãn (giao thức A5).
Dùng lại bản ghi theo đầu trên ảnh gốc từ `robustness.py` (test) và `thresholds.py` (val) – không chạy lại mô hình.

  1. Kích thước đầu (cạnh ngắn): nhỏ < 24 px · vừa 24–63 px · lớn ≥ 64 px → sensitivity, specificity.
  2. Màu mũ (đầu CÓ mũ, gộp val + test cho đủ mẫu): sáng / tối theo độ sáng trung vị vùng nửa trên của đầu
     → tỷ lệ nhận đúng "có mũ" (specificity). Kiểm lỗi demo A3: mũ màu tối bị coi là không mũ.
  3. Loại che đầu (đầu KHÔNG mũ, test): đầu trần / mũ thường / khăn trùm đầu / khác.
     Nhãn gán bằng tay trên ảnh lưới (`sheets`): TOÀN BỘ đầu bị bỏ sót (của cả hai cấu hình) + mẫu ngẫu nhiên
     các đầu được cảnh báo đúng. Tỷ lệ bỏ sót mỗi nhóm ước lượng có trọng số theo tỷ lệ lấy mẫu, CI bootstrap.
     Đây là chỉ số chính: bỏ sót = người không đội mũ bảo hộ mà không bị cảnh báo.

Quyền riêng tư: ảnh lưới chứa mặt người (ảnh công khai của SH17) → chỉ lưu trong `runs/` (không commit), không đưa
vào báo cáo; báo cáo chỉ có số liệu tổng hợp. Không suy đoán tôn giáo / dân tộc – "khăn trùm đầu" là loại vật đội đầu.

    python -m src.safesight.subgroups sheets  --out runs/eval/a6-subgroups      # tạo ảnh lưới + labels.csv
    (gán cột `label` trong labels.csv: bare / cap / scarf / other / unclear / hardhat)
    python -m src.safesight.subgroups analyse --out runs/eval/a6-subgroups
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np

from .robustness import DETECTOR_ONLY, OPERATING
from .stats import bootstrap_ci, fmt_ci, ratio

SIZE_BINS = (("nhỏ (< 24 px)", 0, 24), ("vừa (24–63 px)", 24, 64), ("lớn (≥ 64 px)", 64, 10_000))
HEADWEAR = {"bare": "đầu trần", "cap": "mũ thường (lưỡi trai, len, vải…)", "scarf": "khăn trùm đầu",
            "other": "khác (mũ trùm áo, mặt nạ hàn, tai nghe…)", "unclear": "không rõ (mờ, quá nhỏ, bị che)",
            "hardhat": "thật ra ĐANG đội mũ bảo hộ (lỗi nhãn SH17)"}
DARK_V = 110  # độ sáng (kênh V của HSV, 0–255) dưới ngưỡng này → mũ tối


def head_boxes(images: list[Path], min_side: float = 12) -> list[tuple[int, tuple, str]]:
    """(chỉ số ảnh, hộp đầu, nhãn) theo ĐÚNG thứ tự của robustness.collect / thresholds.collect."""
    from .data.dataset_stats import parse_label_file
    from .eval_head import HEAD_IDS

    out = []
    for i, path in enumerate(images):
        label = path.parent.parent.parent / "labels" / path.parent.name / f"{path.stem}.txt"
        if not label.exists():
            continue
        img = cv2.imread(str(path))
        h, w = img.shape[:2]
        for c, x, y, bw, bh in parse_label_file(label, 12)[0]:
            box = ((x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h)
            if c in HEAD_IDS and min(box[2] - box[0], box[3] - box[1]) >= min_side:
                out.append((i, box, HEAD_IDS[c]))
    return out


def decisions(rec: dict, cfg: dict) -> np.ndarray:
    from .thresholds import says_helmet

    return says_helmet(rec, cfg["mode"], cfg.get("t_det") or 0.0, cfg.get("t_head") or 0.0)


def group_rates(rec: dict, helmet: np.ndarray, mask: np.ndarray, n_boot: int = 1000) -> dict:
    """Sensitivity / specificity trong nhóm `mask`, CI bootstrap theo ảnh."""
    from .thresholds import per_image_counts

    sub = {k: v[mask] for k, v in rec.items()}
    if len(sub["img"]) == 0:
        return {"n_pos": 0, "n_neg": 0}
    per = per_image_counts(sub, helmet[mask])
    out = {"n_pos": int(sub["no_helmet"].sum()), "n_neg": int((~sub["no_helmet"].astype(bool)).sum())}
    if out["n_pos"]:
        out["sensitivity"] = bootstrap_ci(per, lambda s: ratio(s[0], s[0] + s[1]), n_boot=n_boot)
    if out["n_neg"]:
        out["specificity"] = bootstrap_ci(per, lambda s: ratio(s[2], s[2] + s[3]), n_boot=n_boot)
    return out


def brightness(img: np.ndarray, box: tuple) -> float:
    """Độ sáng trung vị (V của HSV) ở nửa trên vùng đầu – nơi có vỏ mũ."""
    x1, y1, x2, y2 = (int(round(v)) for v in box)
    h, w = img.shape[:2]
    x1, y1, x2, y2 = max(0, x1), max(0, y1), min(w, x2), min(h, y2)
    top = img[y1:y1 + max(1, (y2 - y1) // 2), x1:x2]
    return float(np.median(cv2.cvtColor(top, cv2.COLOR_BGR2HSV)[..., 2])) if top.size else float("nan")


def make_sheets(images: list[Path], heads: list, ids: list[int], out: Path, cols: int = 8, rows: int = 7,
                tile: int = 128) -> list[Path]:
    """Ảnh lưới đánh số để gán nhãn loại che đầu (chỉ dùng nội bộ, không commit)."""
    from .head_check import square_crop

    cache, paths = {}, []
    per = cols * rows
    for s in range(0, len(ids), per):
        sheet = np.full((rows * (tile + 18), cols * tile, 3), 30, np.uint8)
        for k, hid in enumerate(ids[s:s + per]):
            i, box, _ = heads[hid]
            if i not in cache:
                cache = {i: cv2.imread(str(images[i]))}
            crop = square_crop(cache[i], box, 0.35, tile)
            r, c = divmod(k, cols)
            y, x = r * (tile + 18), c * tile
            sheet[y + 18:y + 18 + tile, x:x + tile] = crop
            cv2.putText(sheet, str(hid), (x + 4, y + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA)
        p = out / f"sheet-{s // per + 1:02d}.jpg"
        cv2.imwrite(str(p), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
        paths.append(p)
    return paths


def headwear_miss_rates(rows: list[dict], n_boot: int = 1000, seed: int = 0) -> dict:
    """Tỷ lệ bỏ sót theo loại che đầu, ước lượng có trọng số (đầu bị bỏ sót: trọng số 1; mẫu ngẫu nhiên các đầu
    được cảnh báo đúng: trọng số 1 / tỷ lệ lấy mẫu). rows: dict có label, missed_op, missed_det, weight."""
    rng = np.random.default_rng(seed)
    labels = [r["label"] for r in rows]
    w = np.array([float(r["weight"]) for r in rows])
    out = {}
    for tag in ("op", "det"):
        miss = np.array([r[f"missed_{tag}"] in ("1", 1, True) for r in rows])
        for lab in HEADWEAR:
            m = np.array([x == lab for x in labels])
            if not m.any():
                continue

            def rate(idx):
                mm, ww, ms = m[idx], w[idx], miss[idx]
                den = ww[mm].sum()
                return float((ww[mm] * ms[mm]).sum() / den) if den else float("nan")

            full = np.arange(len(rows))
            boots = [rate(rng.integers(0, len(rows), len(rows))) for _ in range(n_boot)]
            out.setdefault(lab, {})[tag] = (rate(full), float(np.nanpercentile(boots, 2.5)),
                                            float(np.nanpercentile(boots, 97.5)))
            out[lab]["n_labelled"] = int(m.sum())
            out[lab][f"n_missed_{tag}"] = int((m & miss).sum())
            out[lab]["est_total"] = float(w[m].sum())
    return out


def cmd_sheets(args) -> None:
    from .data.dataset_stats import list_images

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    images = sorted(list_images(Path(args.images)))
    heads = head_boxes(images)
    rec = dict(np.load(args.test_heads))
    if len(heads) != len(rec["img"]) or any(g != ("no_helmet" if n else "helmet")
                                            for (_, _, g), n in zip(heads, rec["no_helmet"])):
        raise RuntimeError("Thứ tự đầu không khớp với bản ghi – kiểm tra --images / --test-heads")
    pos = rec["no_helmet"].astype(bool)
    miss_op = pos & decisions(rec, OPERATING)
    miss_det = pos & decisions(rec, DETECTOR_ONLY)
    missed = np.flatnonzero(miss_op | miss_det)
    rest = np.setdiff1d(np.flatnonzero(pos), missed)
    rng = np.random.default_rng(args.seed)
    sample = np.sort(rng.choice(rest, min(args.sample, len(rest)), replace=False))
    weight_rest = len(rest) / len(sample)
    ids = sorted(np.concatenate([missed, sample]).tolist())
    rng.shuffle(ids)  # trộn để người gán nhãn không biết đầu nào bị bỏ sót
    sheets = make_sheets(images, heads, ids, out)
    with open(out / "labels.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["head_id", "image", "missed_op", "missed_det", "weight", "label"])
        for hid in sorted(ids):
            wr.writerow([hid, images[heads[hid][0]].name, int(miss_op[hid]), int(miss_det[hid]),
                         1.0 if hid in set(missed.tolist()) else round(weight_rest, 4), ""])
    print(f"{len(missed)} đầu bị bỏ sót + {len(sample)} đầu mẫu (trọng số {weight_rest:.2f}) → {len(sheets)} ảnh lưới")
    print(f"Gán cột `label` trong {out / 'labels.csv'}: " + " / ".join(HEADWEAR))


def cmd_analyse(args) -> None:
    from .data.dataset_stats import list_images

    global OPERATING
    if args.t_head is not None:  # đánh giá cấu hình khác cấu hình chính (ví dụ v0.3 + head-check v2, ngưỡng 0,70)
        OPERATING = {"mode": "override", "t_det": None, "t_head": args.t_head}
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    images = sorted(list_images(Path(args.images)))
    test = dict(np.load(args.test_heads))
    report, lines = {}, []

    # 1. Kích thước đầu (test)
    lines += ["### Theo kích thước đầu (SH17-test)", "",
              "| Nhóm | Đầu không mũ / có mũ | Sensitivity – cấu hình chính [CI] | Specificity – cấu hình chính [CI] | "
              "Sensitivity – chỉ detector [CI] |", "|---|---|---|---|---|"]
    h_op, h_det = decisions(test, OPERATING), decisions(test, DETECTOR_ONLY)
    for name, lo, hi in SIZE_BINS:
        m = (test["head_px"] >= lo) & (test["head_px"] < hi)
        a, b = group_rates(test, h_op, m, args.n_boot), group_rates(test, h_det, m, args.n_boot)
        report.setdefault("size", {})[name] = {"op": a, "det": b}
        f = lambda r, k: fmt_ci(*r[k]) if k in r else "–"
        lines.append(f"| {name} | {a['n_pos']} / {a['n_neg']} | {f(a, 'sensitivity')} | {f(a, 'specificity')} | "
                     f"{f(b, 'sensitivity')} |")

    # 2. Màu mũ (đầu có mũ, val + test)
    val = dict(np.load(args.val_heads))
    val_imgs = None
    if args.val_images_from:
        from .thresholds import val_images

        val_imgs = val_images(Path(args.cppe), Path(args.sh17), Path(args.head_crops))
    rows_color = []
    for name, rec, imgs in (("test", test, images), ("val", val, val_imgs)):
        if imgs is None:
            continue
        heads = head_boxes(imgs)
        if len(heads) != len(rec["img"]):
            print(f"Bỏ qua màu mũ trên {name}: thứ tự đầu không khớp")
            continue
        h_op_r = decisions(rec, OPERATING)
        cache = {}
        for k, (i, box, g) in enumerate(heads):
            if g != "helmet":
                continue
            if i not in cache:
                cache = {i: cv2.imread(str(imgs[i]))}
            rows_color.append((f"{name}-{i}", brightness(cache[i], box), bool(h_op_r[k]), float(rec["head_px"][k])
                               if "head_px" in rec else float("nan")))
    if rows_color:
        lines += ["", f"### Theo màu mũ (đầu có mũ, val + test, {len(rows_color)} đầu; tối = độ sáng V < {DARK_V})", "",
                  "| Nhóm | Số đầu | Nhận đúng \"có mũ\" – cấu hình chính [CI] |", "|---|---|---|"]
        imgs_id = np.array([r[0] for r in rows_color])
        v = np.array([r[1] for r in rows_color])
        ok = np.array([r[2] for r in rows_color], float)
        uniq = {u: j for j, u in enumerate(dict.fromkeys(imgs_id))}
        for name, m in (("sáng", v >= DARK_V), ("tối", v < DARK_V)):
            per = np.zeros((len(uniq), 2))
            for idx in np.flatnonzero(m):
                per[uniq[imgs_id[idx]]] += (ok[idx], 1)
            per = per[per[:, 1] > 0]
            r = bootstrap_ci(per, lambda s: ratio(s[0], s[1]), n_boot=args.n_boot) if len(per) else None
            report.setdefault("helmet_colour", {})[name] = {"n": int(m.sum()), "specificity": r}
            lines.append(f"| {name} | {int(m.sum())} | {fmt_ci(*r) if r else '–'} |")

    # 3. Loại che đầu (đầu không mũ, test – nhãn tay)
    lab_file = Path(args.labels) if args.labels else out / "labels.csv"
    if lab_file.exists():
        rows = [r for r in csv.DictReader(open(lab_file, encoding="utf-8")) if r["label"].strip()]
        # Tính lại "bỏ sót" theo mô hình / cấu hình đang đánh giá. Trọng số giữ theo thiết kế lấy mẫu A6 (mọi ca bỏ sót
        # của A6 + mẫu ngẫu nhiên phần còn lại) – thiết kế phủ mọi đầu nên ước lượng Horvitz–Thompson vẫn không chệch.
        pos = test["no_helmet"].astype(bool)
        m_op, m_det = pos & h_op, pos & h_det
        for r in rows:
            hid = int(r["head_id"])
            r["missed_op"], r["missed_det"] = str(int(m_op[hid])), str(int(m_det[hid]))
        for r in rows:
            r["label"] = r["label"].strip().lower()
        hw = headwear_miss_rates(rows, args.n_boot)
        report["headwear"] = hw
        lines += ["", f"### Theo loại che đầu (đầu không mũ, SH17-test; {len(rows)} đầu gán nhãn tay)", "",
                  "| Loại | Đã gán | Ước lượng số đầu | **Tỷ lệ bỏ sót – cấu hình chính** [CI] | Tỷ lệ bỏ sót – chỉ detector [CI] |",
                  "|---|---|---|---|---|"]
        for lab, text in HEADWEAR.items():
            if lab in hw:
                r = hw[lab]
                lines.append(f"| {text} | {r['n_labelled']} | {r['est_total']:.0f} | {fmt_ci(*r['op'])} | {fmt_ci(*r['det'])} |")
    md = "\n".join(lines) + "\n"
    (out / "subgroups.md").write_text(md, encoding="utf-8")
    (out / "subgroups.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(md)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Nhóm con / thiên lệch của cảnh báo thiếu mũ")
    ap.add_argument("command", choices=("sheets", "analyse"))
    ap.add_argument("--out", default="runs/eval/a6-subgroups")
    ap.add_argument("--images", default="data/raw/sh17-cppe/images/test")
    ap.add_argument("--test-heads", default="runs/eval/a6-robustness/clean-0-heads.npz")
    ap.add_argument("--val-heads", default="runs/eval/a5-thresholds/heads-val.npz")
    ap.add_argument("--val-images-from", action="store_true", default=True)
    ap.add_argument("--cppe", default="data/raw/construction-ppe")
    ap.add_argument("--sh17", default="data/raw/sh17-cppe")
    ap.add_argument("--head-crops", default="data/raw/head-crops")
    ap.add_argument("--sample", type=int, default=200, help="Số đầu được cảnh báo đúng lấy mẫu để gán nhãn")
    ap.add_argument("--t-head", type=float, default=None, help="Ngưỡng head-check (override) khác cấu hình chính")
    ap.add_argument("--labels", default=None, help="labels.csv dùng lại (mặc định: <out>/labels.csv)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n-boot", type=int, default=1000)
    args = ap.parse_args(argv)
    cmd_sheets(args) if args.command == "sheets" else cmd_analyse(args)


if __name__ == "__main__":
    main()
